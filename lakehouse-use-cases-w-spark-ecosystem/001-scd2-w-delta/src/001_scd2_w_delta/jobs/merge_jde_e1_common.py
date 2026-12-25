#!/usr/bin/env python
"""JDE EnterpriseOne (F0901 + F0911) Delta SCD Type 2 pipeline runner."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import delta.tables as dt
import pyspark.sql
import pyspark.sql.functions as F

try:
    from .job_config import ConfigLoader, JobArgs
    from .merge_customer_common import _build_spark_session
except ImportError:
    from job_config import ConfigLoader, JobArgs
    from merge_customer_common import _build_spark_session


F0911_KEYS = [
    "src_env",
    "gldgj",
    "glkco",
    "gldct",
    "gldoc",
    "gljeln",
    "gllt",
    "glextl",
]

F0911_FUNCTIONAL_COLUMNS = [
    "glaid",
    "glaa",
    "glcrcd",
    "glpost",
    "glre",
    "glpo",
    "glfy",
    "glpn",
]

F0911_TECHNICAL_COLUMNS = [
    "date_upd_dw",
    "flag_dw",
    "num_lines",
    "csv_filename",
    "extract_date",
]


def _ensure_namespace(spark: pyspark.sql.SparkSession, full_table_name: str) -> None:
    parts = full_table_name.split(".")
    if len(parts) == 2:
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {parts[0]}")
    elif len(parts) == 3:
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {parts[0]}.{parts[1]}")


def _join_key_condition(left_alias: str, right_alias: str) -> str:
    return " AND ".join(f"{left_alias}.{k} = {right_alias}.{k}" for k in F0911_KEYS)


def _functional_diff_condition(left_alias: str, right_alias: str) -> str:
    return " OR ".join(
        f"NOT ({left_alias}.{c} <=> {right_alias}.{c})" for c in F0911_FUNCTIONAL_COLUMNS
    )


def apply_f0911_scd2_batch(
    spark: pyspark.sql.SparkSession,
    batch_df: pyspark.sql.DataFrame,
    target_table: str,
) -> dict[str, int]:
    """Deduplicate an F0911 change-log batch and merge SCD Type 2 intervals.

    Business semantics modeled after Spark 4.3 ``AUTO CDC`` with
    ``track_history_except_column_list``:
    - Functional changes open a new ``(__START_AT, __END_AT)`` interval with ``is_latest = True``.
    - Technical-only refreshes (newer ``date_upd_dw`` / ``csv_filename`` / ``num_lines`` with
      identical functional columns) update the open interval in place and increment
      ``update_count`` without splitting history.
    - Exact duplicates in the same batch collapse deterministically.
    """
    _ensure_namespace(spark, target_table)

    # Collapse duplicate business keys inside the micro-batch by latest technical delivery
    order_spec = (
        pyspark.sql.Window.partitionBy(*F0911_KEYS)
        .orderBy(F.col("date_upd_dw").desc(), F.col("csv_filename").desc(), F.col("num_lines").desc())
    )
    latest_batch_df = (
        batch_df.withColumn("_rn", F.row_number().over(order_spec))
        .filter(F.col("_rn") == 1)
        .drop("_rn")
        .withColumn(
            "iso_gldgj",
            F.date_add(
                F.make_date(
                    (F.lit(1900) + F.floor(F.col("gldgj") / F.lit(1000))).cast("int"),
                    F.lit(1),
                    F.lit(1),
                ),
                (F.col("gldgj") % F.lit(1000)).cast("int") - F.lit(1),
            ),
        )
    )

    all_payload_cols = F0911_KEYS + ["iso_gldgj"] + F0911_FUNCTIONAL_COLUMNS + F0911_TECHNICAL_COLUMNS

    if not spark.catalog.tableExists(target_table):
        initial_df = (
            latest_batch_df.select(*all_payload_cols)
            .withColumn("__START_AT", F.col("date_upd_dw"))
            .withColumn("__END_AT", F.lit(None).cast("timestamp"))
            .withColumn("is_latest", F.lit(True))
            .withColumn("update_count", F.lit(1).cast("long"))
        )
        initial_df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(
            target_table
        )
        cnt = latest_batch_df.count()
        return {"inserted": cnt, "functional_updates": 0, "technical_refreshes": 0}

    delta_tgt = dt.DeltaTable.forName(spark, target_table)
    tgt_latest = delta_tgt.toDF().filter(F.col("is_latest") == F.lit(True))

    # Split incoming keys into: brand-new keys, functional changes, and technical-only refreshes
    joined = latest_batch_df.alias("src").join(tgt_latest.alias("tgt"), on=F0911_KEYS, how="left")

    tech_only_df = joined.filter(
        F.col("tgt.is_latest").isNotNull() & ~F.expr(_functional_diff_condition("src", "tgt"))
    ).select([F.col(f"src.{c}") for c in all_payload_cols])

    func_changed_df = joined.filter(
        F.col("tgt.is_latest").isNotNull() & F.expr(_functional_diff_condition("src", "tgt"))
    ).select([F.col(f"src.{c}") for c in all_payload_cols])

    new_keys_df = joined.filter(F.col("tgt.is_latest").isNull()).select(
        [F.col(f"src.{c}") for c in all_payload_cols]
    )

    tech_count = tech_only_df.count()
    func_count = func_changed_df.count()
    new_count = new_keys_df.count()

    key_join = _join_key_condition("tgt", "upd")

    if tech_count > 0:
        tech_set = {c: F.col(f"upd.{c}") for c in F0911_TECHNICAL_COLUMNS}
        tech_set["update_count"] = F.col("tgt.update_count") + F.lit(1)
        (
            delta_tgt.alias("tgt")
            .merge(tech_only_df.alias("upd"), f"{key_join} AND tgt.is_latest = true")
            .whenMatchedUpdate(set=tech_set)
            .execute()
        )

    if func_count > 0 or new_count > 0:
        # Step 1: Close prior open intervals for functionally changed keys
        if func_count > 0:
            (
                delta_tgt.alias("tgt")
                .merge(func_changed_df.alias("upd"), f"{key_join} AND tgt.is_latest = true")
                .whenMatchedUpdate(
                    set={
                        "is_latest": F.lit(False),
                        "__END_AT": F.col("upd.date_upd_dw"),
                    }
                )
                .execute()
            )
        # Step 2: Append new open intervals for both functionally changed & brand-new keys
        to_insert = func_changed_df.unionByName(new_keys_df).select(
            *[F.col(c) for c in all_payload_cols],
            F.col("date_upd_dw").alias("__START_AT"),
            F.lit(None).cast("timestamp").alias("__END_AT"),
            F.lit(True).alias("is_latest"),
            F.lit(1).cast("long").alias("update_count"),
        )
        to_insert.write.format("delta").mode("append").saveAsTable(target_table)

    return {
        "inserted": new_count,
        "functional_updates": func_count,
        "technical_refreshes": tech_count,
    }


def run_jde_e1_job(job_name: str, argv: list[str] | None = None) -> dict[str, Any]:
    args = JobArgs.parse_common_args(argv)
    loader = ConfigLoader(args.confs_dir, env=args.env)
    spark_conf = loader.get("spark.yml")[job_name]
    ds_conf = loader.get("datasets.yml")[job_name]

    logger = logging.getLogger("jde_e1_scd2")
    spark = _build_spark_session(job_name, spark_conf)

    # Materialize F0901 Account Master snapshot table
    f0901_table = ds_conf["f0901_table"]
    _ensure_namespace(spark, f0901_table)
    f0901_df = spark.read.parquet(str(Path(ds_conf["inputs"]["f0901_full"])))
    f0901_df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(
        f0901_table
    )

    target_table = ds_conf["table"]
    spark.sql(f"DROP TABLE IF EXISTS {target_table}")

    init_df = spark.read.parquet(str(Path(ds_conf["inputs"]["f0911_init"])))
    batch_stats = [apply_f0911_scd2_batch(spark, init_df, target_table)]

    for delta_path in ds_conf["inputs"]["f0911_deltas"]:
        delta_df = spark.read.parquet(str(Path(delta_path)))
        batch_stats.append(apply_f0911_scd2_batch(spark, delta_df, target_table))

    logger.info("Completed JDE E1 job=%s stats=%s", job_name, batch_stats)
    return {"f0901_table": f0901_table, "f0911_table": target_table, "batch_stats": batch_stats}
