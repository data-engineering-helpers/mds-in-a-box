#!/usr/bin/env python
"""Tests for JDE E1 (F0901 + F0911) Delta Lake SCD Type 2 on Spark 4.3.0 + Delta 4.5.0."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pyspark.sql.functions as F
from jobs import merge_jde_e1_common, merge_jde_e1_f0911_simple
from pyspark.sql import SparkSession


def _ensure_jde_e1_datasets() -> None:
    jde_root = Path("../data/jde_e1")
    if (jde_root / "e1_f0911/init").exists() and (jde_root / "e1_f0901/full2").exists():
        return
    gen_path = (
        Path(__file__).resolve().parents[3]
        / "../000-data-setup/src/000_data_setup/generate_jde_e1_datasets.py"
    ).resolve()
    spec = importlib.util.spec_from_file_location("generate_jde_e1_datasets", gen_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main(["--data-root", str(jde_root)])


def _local_spark() -> SparkSession:
    return (
        SparkSession.builder.appName("test-jde-e1-scd2")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.jars.packages", "io.delta:delta-spark_4.3_2.13:4.5.0")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .enableHiveSupport()
        .getOrCreate()
    )


def test_merge_jde_e1_f0911_generated_datasets() -> None:
    _ensure_jde_e1_datasets()
    merge_jde_e1_f0911_simple.main(argv=["--confs-dir", "confs", "--env", "local"])
    spark = _local_spark()

    scd2 = spark.table("bronze.f_e1_f0911_scd2")
    f0901 = spark.table("bronze.e1_f0901")

    # 4 baseline edge-case keys + 50 synthetic rows -> 54 latest rows; 2 functional updates -> 56 total intervals
    assert scd2.filter(F.col("is_latest") == True).count() == 54  # noqa: E712
    assert scd2.count() == 56

    # ERP_EU_02 line stayed on 1 open SCD2 interval despite 3 deliveries & duplicate rows in inc2
    eu2 = scd2.filter(F.col("bck_sys") == "ERP_EU_02").collect()
    assert len(eu2) == 1
    assert eu2[0]["update_count"] == 3
    assert eu2[0]["csv_filename"] == "e1-f0911-ERP_EU_02-inc-2026-12-03-000001.csv"
    assert eu2[0]["extract_year"] == 2026
    assert eu2[0]["extract_month"] == 12
    assert eu2[0]["extract_day"] == 3

    # ERP_EU_01 doc 100001 captured backdated GLAA zeroing (-174500 -> 0) and glre='V' across 2 contiguous intervals
    eu1_zero = (
        scd2.filter((F.col("bck_sys") == "ERP_EU_01") & (F.col("gldoc") == 100001))
        .orderBy("__START_AT")
        .collect()
    )
    assert len(eu1_zero) == 2
    assert eu1_zero[0]["glaa"] == -174500 and eu1_zero[0]["is_latest"] is False
    assert eu1_zero[1]["glaa"] == 0 and eu1_zero[1]["glre"] == "V" and eu1_zero[1]["is_latest"] is True
    assert eu1_zero[0]["__END_AT"] == eu1_zero[1]["__START_AT"]
    assert str(eu1_zero[1]["iso_gldgj"]) == "2024-03-07"

    # ERP_NA_01 future ledger date 2027-01-01 resolved cleanly from CYYDDD=127001
    na1 = scd2.filter(F.col("bck_sys") == "ERP_NA_01").collect()
    assert len(na1) == 1
    assert str(na1[0]["iso_gldgj"]) == "2027-01-01"

    # Every latest F0911 row resolves cleanly to a matching (bck_sys, gmaid) F0901 account record
    joined = (
        scd2.filter(F.col("is_latest") == True)  # noqa: E712
        .join(
            f0901,
            (scd2["bck_sys"] == f0901["bck_sys"]) & (scd2["glaid"] == f0901["gmaid"]),
            how="inner",
        )
    )
    assert joined.count() == 54


def test_merge_jde_e1_f0911_checked_in_csv_samples() -> None:
    """Validate lightweight Git-tracked comma CSV fixtures under samples/jde_e1/."""
    spark = _local_spark()
    samples_root = Path(__file__).resolve().parents[2] / "samples/jde_e1"
    table_name = "bronze.f_e1_f0911_sample_scd2"
    spark.sql(f"DROP TABLE IF EXISTS {table_name}")

    f0901 = merge_jde_e1_common.read_f0901_csv(
        spark, samples_root / "e1_f0901", file_glob="e1-f0901-*-full-2026-12-02-*.csv"
    )
    assert f0901.count() == 5

    # Wave 1: initial CSVs (*-init-*.csv)
    w1 = merge_jde_e1_common.read_f0911_csv_batch(
        spark, samples_root / "e1_f0911", file_glob="*-init-*.csv"
    )
    merge_jde_e1_common.apply_f0911_scd2_batch(spark, w1, table_name)

    # Wave 2 & Wave 3: daily incremental CSVs (*-inc-2026-12-02-*.csv, *-inc-2026-12-03-*.csv)
    for day_tag in ("2026-12-02", "2026-12-03"):
        wi = merge_jde_e1_common.read_f0911_csv_batch(
            spark, samples_root / "e1_f0911", file_glob=f"*-inc-{day_tag}-*.csv"
        )
        merge_jde_e1_common.apply_f0911_scd2_batch(spark, wi, table_name)

    out = spark.table(table_name)
    assert out.filter(F.col("is_latest") == True).count() == 4  # noqa: E712
    assert out.count() == 6
