#!/usr/bin/env python
"""Generate deterministic synthetic JD Edwards EnterpriseOne (F0901 & F0911) datasets.

Generates standard comma-delimited (``,``), uncompressed CSV files under ``--data-root`` using
public, backend-agnostic technical conventions:

- ``e1_f0901`` (Account Master per-backend full snapshots ``full1``, ``full2``):
  ``bck-sys=<bck-sys-id>/extract-year=YYYY/extract-month=MM/extract-day=DD/e1-f0901-<bck-sys-id>-full-YYYY-MM-DD-NNNNNN.csv``
- ``e1_f0911`` (Account Ledger ``init``, ``inc1``, ``inc2`` batches):
  ``bck-sys=<bck-sys-id>/extract-year=YYYY/extract-month=MM/extract-day=DD/e1-f0911-<bck-sys-id>-{init,inc}-YYYY-MM-DD-NNNNNN.csv``

Technical metadata uses public names (``bck_sys``, ``export_date``, ``csv_row_num``) and
partition folders ``extract-year``, ``extract-month``, ``extract-day``, reserving the word
"delta" exclusively for Delta Lake.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

F0901_COLUMNS = [
    "bck_sys",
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

F0911_CSV_COLUMNS = [
    "bck_sys",
    "gldgj",
    "glkco",
    "gldct",
    "gldoc",
    "gljeln",
    "gllt",
    "glextl",
    "glaid",
    "glaa",
    "glcrcd",
    "glpost",
    "glre",
    "glpo",
    "glfy",
    "glpn",
    "export_date",
    "csv_row_num",
]


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate deterministic JDE E1 (F0901 & F0911) comma-CSV datasets.",
    )
    parser.add_argument("--data-root", type=str, default="../data/jde_e1")
    parser.add_argument("--base-date", type=str, default="2026-12-01")
    parser.add_argument(
        "--extra-synthetic-rows",
        type=int,
        default=50,
        help="Additional deterministic synthetic F0911 ledger lines to append per initial wave.",
    )
    return parser.parse_args(argv)


def _write_csv(path: Path, columns: list[str], rows: list[list[object]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(columns)
        writer.writerows(rows)
    print(f"jde_e1 csv written: path={path} rows={len(rows)}")
    return len(rows)


def _partition_csv_file(
    batch_root: Path,
    dataset_prefix: str,
    bck_sys: str,
    extract_d: date,
    batch_kind: str,
    seq_num: int = 1,
) -> Path:
    iso_d = extract_d.isoformat()
    filename = f"{dataset_prefix}-{bck_sys}-{batch_kind}-{iso_d}-{seq_num:06d}.csv"
    return (
        batch_root
        / f"bck-sys={bck_sys}"
        / f"extract-year={extract_d.year:04d}"
        / f"extract-month={extract_d.month:02d}"
        / f"extract-day={extract_d.day:02d}"
        / filename
    )


def _write_f0901_snapshot(batch_root: Path, extract_d: date, rows: list[list[object]]) -> int:
    """Write F0901 rows partitioned by backend system ID (``bck_sys``)."""
    by_backend: dict[str, list[list[object]]] = {}
    for row in rows:
        by_backend.setdefault(str(row[0]), []).append(row)
    total = 0
    for bck_sys, bck_rows in sorted(by_backend.items()):
        total += _write_csv(
            _partition_csv_file(batch_root, "e1-f0901", bck_sys, extract_d, "full"),
            F0901_COLUMNS,
            bck_rows,
        )
    return total


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    d1 = date.fromisoformat(args.base_date)
    d2 = d1 + timedelta(days=1)
    d3 = d1 + timedelta(days=2)
    root = Path(args.data_root)

    ts1 = datetime(d1.year, d1.month, d1.day, 8, 15, 0, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ts2 = datetime(d2.year, d2.month, d2.day, 9, 30, 0, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ts3 = datetime(d3.year, d3.month, d3.day, 16, 0, 0, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. F0901 Account Master full snapshots (partitioned by backend system)
    f0901_v1 = [
        ["ERP_EU_01", "00001001", "00100", "CC0100", "7010", "001", "Retail Sales EU", "P", "EUR", d1.isoformat()],
        ["ERP_EU_02", "00001002", "00200", "CC0200", "6020", "010", "Store Operations EU", "P", "EUR", d1.isoformat()],
        ["ERP_NA_01", "00001003", "00300", "CC0300", "4010", "000", "Accruals NA", "P", "USD", d1.isoformat()],
        ["ERP_EU_01", "00001004", "00100", "CC0150", "7090", "002", "Clearings EU", "N", "EUR", d1.isoformat()],
    ]
    f0901_v2 = [
        ["ERP_EU_01", "00001001", "00100", "CC0100", "7010", "001", "Retail Sales EU (Omnichannel)", "P", "EUR", d2.isoformat()],
        ["ERP_EU_02", "00001002", "00200", "CC0200", "6020", "010", "Store Operations EU", "P", "EUR", d2.isoformat()],
        ["ERP_NA_01", "00001003", "00300", "CC0300", "4010", "000", "Accruals NA", "P", "USD", d2.isoformat()],
        ["ERP_EU_01", "00001004", "00100", "CC0150", "7090", "002", "Clearings EU (Reconciled)", "P", "EUR", d2.isoformat()],
        ["ERP_EU_02", "00001005", "00200", "CC0200", "7099", "000", "Adjustments EU", "P", "EUR", d2.isoformat()],
    ]
    assert _write_f0901_snapshot(root / "e1_f0901/full1", d1, f0901_v1) == 4
    assert _write_f0901_snapshot(root / "e1_f0901/full2", d2, f0901_v2) == 5

    # 2. F0911 Initial wave (edge cases + optional synthetic bulk lines)
    init_eu1 = [
        ["ERP_EU_01", 124067, "00100", "JE", 100001, "1", "AA", "000", "00001001", -174500, "EUR", "P", "", "", 24, 3, ts1, 1],
        ["ERP_EU_01", 126335, "00100", "JE", 100002, "1", "AA", "000", "00001004", 125000, "EUR", "P", "", "", 26, 12, ts1, 2],
    ]
    for i in range(args.extra_synthetic_rows):
        init_eu1.append(
            ["ERP_EU_01", 126335, "00100", "JE", 900000 + i, "1", "AA", "000", "00001001", 1000 + i * 25, "EUR", "P", "", "", 26, 12, ts1, 3 + i]
        )
    init_eu2 = [
        ["ERP_EU_02", 124366, "00200", "DG", 200001, "2", "RA", "000", "00001002", 3726, "EUR", "P", "", "", 24, 12, ts1, 1],
    ]
    _write_csv(_partition_csv_file(root / "e1_f0911/init", "e1-f0911", "ERP_EU_01", d1, "init"), F0911_CSV_COLUMNS, init_eu1)
    _write_csv(_partition_csv_file(root / "e1_f0911/init", "e1-f0911", "ERP_EU_02", d1, "init"), F0911_CSV_COLUMNS, init_eu2)

    # 3. F0911 Incremental wave 1: backdated GLAA zeroing + GLRE='V', technical-only re-emission, and future ledger date
    inc1_eu1 = [
        ["ERP_EU_01", 124067, "00100", "JE", 100001, "1", "AA", "000", "00001001", 0, "EUR", "P", "V", "-174500", 24, 3, ts2, 1],
    ]
    inc1_eu2 = [
        ["ERP_EU_02", 124366, "00200", "DG", 200001, "2", "RA", "000", "00001002", 3726, "EUR", "P", "", "", 24, 12, ts2, 1],
    ]
    inc1_na1 = [
        ["ERP_NA_01", 127001, "00300", "MP", 300001, "1", "AA", "000", "00001003", 98000, "USD", "P", "", "", 27, 1, ts2, 1],
    ]
    _write_csv(_partition_csv_file(root / "e1_f0911/inc1", "e1-f0911", "ERP_EU_01", d2, "inc"), F0911_CSV_COLUMNS, inc1_eu1)
    _write_csv(_partition_csv_file(root / "e1_f0911/inc1", "e1-f0911", "ERP_EU_02", d2, "inc"), F0911_CSV_COLUMNS, inc1_eu2)
    _write_csv(_partition_csv_file(root / "e1_f0911/inc1", "e1-f0911", "ERP_NA_01", d2, "inc"), F0911_CSV_COLUMNS, inc1_na1)

    # 4. F0911 Incremental wave 2: exact duplicate row inside one CSV + functional restatement
    inc2_eu2 = [
        ["ERP_EU_02", 124366, "00200", "DG", 200001, "2", "RA", "000", "00001002", 3726, "EUR", "P", "", "", 24, 12, ts3, 1],
        ["ERP_EU_02", 124366, "00200", "DG", 200001, "2", "RA", "000", "00001002", 3726, "EUR", "P", "", "", 24, 12, ts3, 1],
    ]
    inc2_eu1 = [
        ["ERP_EU_01", 126335, "00100", "JE", 100002, "1", "AA", "000", "00001004", 149500, "EUR", "P", "", "", 26, 12, ts3, 1],
    ]
    _write_csv(_partition_csv_file(root / "e1_f0911/inc2", "e1-f0911", "ERP_EU_02", d3, "inc"), F0911_CSV_COLUMNS, inc2_eu2)
    _write_csv(_partition_csv_file(root / "e1_f0911/inc2", "e1-f0911", "ERP_EU_01", d3, "inc"), F0911_CSV_COLUMNS, inc2_eu1)


if __name__ == "__main__":
    main()
