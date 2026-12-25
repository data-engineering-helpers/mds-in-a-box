#!/usr/bin/env python
"""Generate deterministic synthetic JD Edwards EnterpriseOne (F0901 & F0911) datasets.

Generates:
- ``e1_f0901`` (Account Master full snapshots ``full1``, ``full2``): short account ID
  ``gmaid``, company ``gmco``, business unit ``gmmcu``, object account ``gmobj``,
  subsidiary ``gmsub``, description ``gmdl01``, posting edit ``gmpec``, currency ``gmcrcd``.
- ``e1_f0911`` (Account Ledger incremental change-log batches ``init``, ``delta1``, ``delta2``):
  8-field business key (``src_env``, ``gldgj``, ``glkco``, ``gldct``, ``gldoc``, ``gljeln``,
  ``gllt``, ``glextl``), ledger amounts ``glaa``, posted/reversal flags, extract timestamp
  ``date_upd_dw``, and lineage fields (``csv_filename``, ``num_lines``, ``flag_dw``,
  ``extract_date``).

Edge cases included for SCD Type 2 testing:
1. Technical-only re-emission (same functional fields, newer ``date_upd_dw``/``csv_filename``).
2. Late backdated ``GLAA`` zeroing (e.g. posted ``PL1`` line zeroed 646 days later).
3. Void/reversal flag change (``glre='V'``) across intervals.
4. Future ledger date (``gldgj=127001`` / 2027-01-01).
5. Exact back-to-back duplicate delivery inside a single extract batch.
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
from pathlib import Path

import pyspark.sql.functions as F
import pyspark.sql.types as T
from pyspark.sql import DataFrame, SparkSession

F0901_COLUMNS = [
    "gmaid",
    "gmco",
    "gmmcu",
    "gmobj",
    "gmsub",
    "gmdl01",
    "gmpec",
    "gmcrcd",
    "extraction_date",
]

F0911_SCHEMA = T.StructType(
    [
        T.StructField("src_env", T.StringType(), False),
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
        T.StructField("date_upd_dw", T.TimestampType(), False),
        T.StructField("flag_dw", T.IntegerType(), True),
        T.StructField("num_lines", T.LongType(), True),
        T.StructField("csv_filename", T.StringType(), False),
        T.StructField("extract_date", T.DateType(), False),
    ]
)

F0901_SCHEMA = T.StructType(
    [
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


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate deterministic JDE E1 (F0901 & F0911) sample datasets.",
    )
    parser.add_argument("--data-root", type=str, default="../data/jde_e1")
    parser.add_argument("--base-date", type=str, default="2026-12-01")
    return parser.parse_args(argv)


def _write_parquet_dataset(df: DataFrame, output_path: Path, partition_col: str) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.coalesce(1).write.mode("overwrite").partitionBy(partition_col).parquet(str(output_path))
    count = df.count()
    print(f"jde_e1 dataset written: path={output_path} rows={count}")
    return count


def _build_f0901_batches(spark: SparkSession, d1: date, d2: date) -> tuple[DataFrame, DataFrame]:
    accounts_v1 = [
        ("00001001", "00075", "PL0100", "7010", "001", "Retail Sales PL", "P", "PLN", d1),
        ("00001002", "00006", "IT0200", "6020", "010", "Store Ops IT", "P", "EUR", d1),
        ("00001003", "00168", "FR0100", "4010", "000", "Accruals FR0", "P", "EUR", d1),
        ("00001004", "00001", "FR0300", "7090", "002", "Clearings FR1", "N", "EUR", d1),
    ]
    accounts_v2 = [
        ("00001001", "00075", "PL0100", "7010", "001", "Retail Sales PL (Omnichannel)", "P", "PLN", d2),
        ("00001002", "00006", "IT0200", "6020", "010", "Store Ops IT", "P", "EUR", d2),
        ("00001003", "00168", "FR0100", "4010", "000", "Accruals FR0", "P", "EUR", d2),
        ("00001004", "00001", "FR0300", "7090", "002", "Clearings FR1 (Omnichannel)", "P", "EUR", d2),
        ("00001005", "00075", "PL0100", "7099", "000", "Adjustments PL", "P", "PLN", d2),
    ]
    return (
        spark.createDataFrame(accounts_v1, schema=F0901_SCHEMA).select(*F0901_COLUMNS),
        spark.createDataFrame(accounts_v2, schema=F0901_SCHEMA).select(*F0901_COLUMNS),
    )


def _build_f0911_batches(
    spark: SparkSession, d1: date, d2: date, d3: date
) -> tuple[DataFrame, DataFrame, DataFrame]:
    ts1 = datetime(d1.year, d1.month, d1.day, 8, 15, 0)
    ts2 = datetime(d2.year, d2.month, d2.day, 9, 30, 0)
    ts3 = datetime(d3.year, d3.month, d3.day, 16, 3, 38)

    # Batch 1 (init): initial general ledger deliveries including historical & normal entries
    init_rows = [
        # (src_env, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl, glaid, glaa, glcrcd, glpost, glre, glpo, glfy, glpn, date_upd_dw, flag_dw, num_lines, csv_filename, extract_date)
        ("PL1", 124067, "00075", "70", 24000160, "1", "AA", "000", "00001001", -174589, "PLN", "P", "", "", 24, 3, ts1, 9, 1001, "20240307223210_DELTA_T_E1_F0911.csv.gz", d1),
        ("IT1", 124366, "00006", "DG", 22450146, "2", "RA", "000", "00001002", 3726, "EUR", "P", "", "", 24, 12, ts1, 9, 1, "20250101090000_DELTA_T_E1_F0911.csv.gz", d1),
        ("FR1", 126335, "00001", "JE", 55001122, "1", "AA", "000", "00001004", 125000, "EUR", "P", "", "", 26, 12, ts1, 9, 42, "20261201081500_DELTA_T_E1_F0911.csv.gz", d1),
    ]

    # Batch 2 (delta1):
    # - IT1 key is functionally IDENTICAL (technical refresh only: newer date_upd_dw/csv_filename/num_lines -> no new SCD2 interval)
    # - PL1 key undergoes functional GLAA zeroing (-174589 -> 0) and glre='V' reversal
    # - FR0 future ledger date 2027-01-01 (gldgj=127001) arrives cleanly
    delta1_rows = [
        ("IT1", 124366, "00006", "DG", 22450146, "2", "RA", "000", "00001002", 3726, "EUR", "P", "", "", 24, 12, ts2, 9, 77, "20250417152911_DELTA_T_E1_F0911.csv.gz", d2),
        ("PL1", 124067, "00075", "70", 24000160, "1", "AA", "000", "00001001", 0, "PLN", "P", "V", "-174589", 24, 3, ts2, 9, 27116547, "20251213061428_DELTA_T_E1_F0911.csv.gz", d2),
        ("FR0", 127001, "00168", "MP", 1939570, "1", "AA", "000", "00001003", 98000, "EUR", "P", "", "", 27, 1, ts2, 9, 12, "20261214162123_DELTA_T_E1_F0911.csv.gz", d2),
    ]

    # Batch 3 (delta2):
    # - Exact duplicate delivery of IT1 inside one CSV export (2 identical rows, 1 SCD2 state)
    # - Functional restatement on FR1 (glaa 125000 -> 149500)
    delta2_rows = [
        ("IT1", 124366, "00006", "DG", 22450146, "2", "RA", "000", "00001002", 3726, "EUR", "P", "", "", 24, 12, ts3, 9, 1, "20250604160338_DELTA_T_E1_F0911.csv.gz", d3),
        ("IT1", 124366, "00006", "DG", 22450146, "2", "RA", "000", "00001002", 3726, "EUR", "P", "", "", 24, 12, ts3, 9, 1, "20250604160338_DELTA_T_E1_F0911.csv.gz", d3),
        ("FR1", 126335, "00001", "JE", 55001122, "1", "AA", "000", "00001004", 149500, "EUR", "P", "", "", 26, 12, ts3, 9, 19, "20261203160338_DELTA_T_E1_F0911.csv.gz", d3),
    ]

    return (
        spark.createDataFrame(init_rows, schema=F0911_SCHEMA),
        spark.createDataFrame(delta1_rows, schema=F0911_SCHEMA),
        spark.createDataFrame(delta2_rows, schema=F0911_SCHEMA),
    )


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    d1 = date.fromisoformat(args.base_date)
    d2 = d1 + timedelta(days=1)
    d3 = d1 + timedelta(days=2)
    root = Path(args.data_root)

    spark = (
        SparkSession.builder.appName("generate-jde-e1-datasets")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.shuffle.partitions", "2")
        .getOrCreate()
    )

    f0901_v1, f0901_v2 = _build_f0901_batches(spark, d1, d2)
    assert _write_parquet_dataset(f0901_v1, root / "e1_f0901/full1", "extraction_date") == 4
    assert _write_parquet_dataset(f0901_v2, root / "e1_f0901/full2", "extraction_date") == 5

    f0911_init, f0911_d1, f0911_d2 = _build_f0911_batches(spark, d1, d2, d3)
    assert _write_parquet_dataset(f0911_init, root / "e1_f0911/init", "extract_date") == 3
    assert _write_parquet_dataset(f0911_d1, root / "e1_f0911/delta1", "extract_date") == 3
    assert _write_parquet_dataset(f0911_d2, root / "e1_f0911/delta2", "extract_date") == 3
    # Keep Spark SQL helper available for ISO Julian conversion verification
    _ = F.lit(1)


if __name__ == "__main__":
    main()
