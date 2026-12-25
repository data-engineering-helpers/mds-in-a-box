#!/usr/bin/env python
"""Tests for JDE E1 (F0901 + F0911) Delta SCD Type 2 pipeline on Spark 4.3.0 + Delta 4.5.0."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pyspark.sql.functions as F
from jobs import merge_jde_e1_f0911_simple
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


def test_merge_jde_e1_f0911_simple() -> None:
    _ensure_jde_e1_datasets()
    merge_jde_e1_f0911_simple.main(argv=["--confs-dir", "confs", "--env", "local"])

    spark = (
        SparkSession.builder.appName("test-jde-e1-scd2")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.jars.packages", "io.delta:delta-spark_4.3_2.13:4.5.0")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .enableHiveSupport()
        .getOrCreate()
    )

    scd2 = spark.table("bronze.f_e1_f0911_scd2")
    f0901 = spark.table("bronze.e1_f0901")

    # 4 unique keys overall: PL1 (2 intervals), FR1 (2 intervals), IT1 (1 interval), FR0 (1 interval) -> 6 rows total
    assert scd2.count() == 6
    assert scd2.filter(F.col("is_latest") == True).count() == 4  # noqa: E712

    # IT1 stayed on 1 open SCD2 interval despite 3 deliveries + duplicate rows in delta2
    it1 = scd2.filter(F.col("src_env") == "IT1").collect()
    assert len(it1) == 1
    assert it1[0]["update_count"] == 3
    assert it1[0]["csv_filename"] == "20250604160338_DELTA_T_E1_F0911.csv.gz"

    # PL1 captured functional GLAA zeroing (-174589 -> 0) and glre='V' across 2 contiguous intervals
    pl1 = scd2.filter(F.col("src_env") == "PL1").orderBy("__START_AT").collect()
    assert len(pl1) == 2
    assert pl1[0]["glaa"] == -174589 and pl1[0]["is_latest"] is False
    assert pl1[1]["glaa"] == 0 and pl1[1]["glre"] == "V" and pl1[1]["is_latest"] is True
    assert pl1[0]["__END_AT"] == pl1[1]["__START_AT"]
    assert str(pl1[1]["iso_gldgj"]) == "2024-03-07"

    # FR0 future ledger date 2027-01-01 resolved properly from CYYDDD=127001
    fr0 = scd2.filter(F.col("src_env") == "FR0").collect()
    assert len(fr0) == 1
    assert str(fr0[0]["iso_gldgj"]) == "2027-01-01"

    # Every latest F0911 row resolves cleanly to an F0901 account master record
    joined = (
        scd2.filter(F.col("is_latest") == True)  # noqa: E712
        .join(f0901, F.col("glaid") == F.col("gmaid"), how="inner")
    )
    assert joined.count() == 4
