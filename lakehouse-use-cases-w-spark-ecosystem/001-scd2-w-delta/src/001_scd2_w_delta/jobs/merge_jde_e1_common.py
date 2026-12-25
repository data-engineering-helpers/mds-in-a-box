#!/usr/bin/env python
"""JDE EnterpriseOne (F0901 + F0911) Delta Lake SCD Type 2 pipeline runner."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import delta.tables as dt
import pyspark.sql
import pyspark.sql.functions as F
import pyspark.sql.types as T

try:
    from .job_config import ConfigLoader, JobArgs
    from .merge_customer_common import _build_spark_session
except ImportError:
    from job_config import ConfigLoader, JobArgs
    from merge_customer_common import _build_spark_session


F0911_KEYS = [
    "bck_sys",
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
    "export_date",
    "csv_filename",
    "csv_row_num",
    "extract_year",
    "extract_month",
    "extract_day",
]

F0911_CSV_SCHEMA = T.StructType(
    [
        T.StructField("bck_sys", T.StringType(), False),
        T.StructField("gldgj", T.LongType(), False),
        T.StructField("glkco", T.StringType(), False),
        T.StructField("gldct", T.StringType(), False),
        T.StructField("gldoc", T.LongType(), False),
        T.StructField("gljeln", T.StringType(), False),
        T.StructField("gllt", T.StringType(), False),
        T.StructField("glextl", T.StringType(), False),
        T.StructField("glaid", T.StringType(), True),
        T.StructField("glaa", T.LongType(), True),
        T.StructField("glcrcd", T.StringType(), True),
        T.StructField("glpost", T.StringType(), True),
        T.StructField("glre", T.StringType(), True),
        T.StructField("glpo", T.StringType(), True),
        T.StructField("glfy", T.IntegerType(), True),
        T.StructField("glpn", T.IntegerType(), True),
        T.StructField("export_date", T.TimestampType(), False),
        T.StructField("csv_row_num", T.LongType(), True),
    ]
)

F0901_CSV_SCHEMA = T.StructType(
    [
        T.StructField("bck_sys", T.StringType(), False),
        T.StructField("gmaid", T.StringType(), False),
        T.StructField("gmco", T.StringType(), False),
        T.StructField("gmmcu", T.StringType(), False),
        T.StructField("gmobj", T.StringType(), False),
        T.StructField("gmsub", T.StringType(), False),
        T.StructField("gmdl01", T.StringType(), True),
        T.StructField("gmpec", T.StringType(), True),
        T.StructField("gmcrcd", T.StringType(), True),
        T.StructField("extraction_date", T.DateType(), False),
    ]
)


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


def read_f0911_csv_batch(
    spark: pyspark.sql.SparkSession, path: str | Path, file_glob: str = "*.csv"
) -> pyspark.sql.DataFrame:
    """Read standard comma-delimited F0911 CSV exports and enrich path lineage metadata."""
    raw_df = (
        spark.read.format("csv")
        .option("header", "true")
        .option("sep", ",")
        .option("recursiveFileLookup", "true")
        .option("pathGlobFilter", file_glob)
        .schema(F0911_CSV_SCHEMA)
        .load(str(path))
    )
    src_path = F.col("_metadata.file_path")
    return (
        raw_df.withColumn("csv_filename", F.element_at(F.split(src_path, "/"), -1))
        .withColumn("extract_year", F.regexp_extract(src_path, r"extract-year=(\d{4})", 1).cast("int"))
        .withColumn("extract_month", F.regexp_extract(src_path, r"extract-month=(\d{2})", 1).cast("int"))
        .withColumn("extract_day", F.regexp_extract(src_path, r"extract-day=(\d{2})", 1).cast("int"))
    )


def read_f0901_csv(
    spark: pyspark.sql.SparkSession, path: str | Path, file_glob: str = "*.csv"
) -> pyspark.sql.DataFrame:
    """Read standard comma-delimited F0901 per-backend full snapshot CSV exports."""
    return (
        spark.read.format("csv")
        .option("header", "true")
        .option("sep", ",")
        .option("recursiveFileLookup", "true")
        .option("pathGlobFilter", file_glob)
        .schema(F0901_CSV_SCHEMA)
        .load(str(path))
    )


def apply_f0911_scd2_batch(
    spark: pyspark.sql.SparkSession,
    batch_df: pyspark.sql.DataFrame,
    target_table: str,
) -> dict[str, int]:
    """Deduplicate an F0911 incremental batch and merge Delta Lake SCD Type 2 intervals.

    Business semantics modeled after Spark 4.3 ``AUTO CDC`` with
    ``track_history_except_column_list``:
    - Functional changes open a new ``(__START_AT, __END_AT)`` interval with ``is_latest = True``.
    - Technical-only refreshes (newer ``export_date`` / ``csv_filename`` / ``csv_row_num`` with
      identical functional columns) update the open interval in place and increment
      ``update_count`` without splitting history.
    - Exact duplicates in the same batch collapse deterministically.
    """
    _ensure_namespace(spark, target_table)

    # Collapse duplicate business keys inside the batch by latest technical delivery
    order_spec = (
        pyspark.sql.Window.partitionBy(*F0911_KEYS)
        .orderBy(F.col("export_date").desc(), F.col("csv_filename").desc(), F.col("csv_row_num").desc())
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
            .withColumn("__START_AT", F.col("export_date"))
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
        if func_count > 0:
            (
                delta_tgt.alias("tgt")
                .merge(func_changed_df.alias("upd"), f"{key_join} AND tgt.is_latest = true")
                .whenMatchedUpdate(
                    set={
                        "is_latest": F.lit(False),
                        "__END_AT": F.col("upd.export_date"),
                    }
                )
                .execute()
            )
        to_insert = func_changed_df.unionByName(new_keys_df).select(
            *[F.col(c) for c in all_payload_cols],
            F.col("export_date").alias("__START_AT"),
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

    # Materialize F0901 Account Master full snapshot table
    f0901_table = ds_conf["f0901_table"]
    _ensure_namespace(spark, f0901_table)
    f0901_df = read_f0901_csv(spark, Path(ds_conf["inputs"]["f0901_full"]))
    f0901_df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(
        f0901_table
    )

    target_table = ds_conf["table"]
    spark.sql(f"DROP TABLE IF EXISTS {target_table}")

    init_df = read_f0911_csv_batch(spark, Path(ds_conf["inputs"]["f0911_init"]))
    batch_stats = [apply_f0911_scd2_batch(spark, init_df, target_table)]

    for inc_path in ds_conf["inputs"]["f0911_inc"]:
        inc_df = read_f0911_csv_batch(spark, Path(inc_path))
        batch_stats.append(apply_f0911_scd2_batch(spark, inc_df, target_table))

    logger.info("Completed JDE E1 job=%s stats=%s", job_name, batch_stats)
    return {"f0901_table": f0901_table, "f0911_table": target_table, "batch_stats": batch_stats}
