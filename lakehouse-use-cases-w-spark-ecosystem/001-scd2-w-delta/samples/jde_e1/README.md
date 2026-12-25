# JDE EnterpriseOne (`F0901` & `F0911`) Synthetic Sample CSVs

Small, uncompressed, standard comma-delimited (`,`) synthetic CSV fixtures checked into Git so GitHub renders them directly and anyone can run the SCD2 demonstrator out of the box.

## Directory & File Naming Convention

- **Account Master (`e1_f0901` — per-backend-system full snapshots):**
  `e1_f0901/bck-sys=<bck-sys-id>/extract-year=YYYY/extract-month=MM/extract-day=DD/e1-f0901-<bck-sys-id>-full-YYYY-MM-DD-NNNNNN.csv`
- **Account Ledger (`e1_f0911` — per-backend-system initial & incremental exports):**
  `e1_f0911/bck-sys=<bck-sys-id>/extract-year=YYYY/extract-month=MM/extract-day=DD/e1-f0911-<bck-sys-id>-{init,inc}-YYYY-MM-DD-NNNNNN.csv`
  - Uses `init` for initial loads and `inc` for daily incremental exports (reserving the word **delta** strictly for **Delta Lake**).
  - Generic non-ERP technical metadata columns: `bck_sys` (backend system ID, part of the 8-field composite business key), `export_date` (ISO-8601 extract timestamp for `sequence_by`), and `csv_row_num` (row sequence inside the CSV file), alongside Hive partition columns `extract-year`, `extract-month`, `extract-day`.
