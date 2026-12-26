-- Native Spark 4.3 Declarative Pipelines (SDP) AUTO CDC SCD Type 2 in SQL
-- Companion to jde_e1_f0911_auto_cdc.py; shares f_e1_f0911_raw_stream.
--
-- Runtime note:
--   AUTO CDC requires a catalog/table provider implementing DSv2 SupportsRowLevelOperations
--   (e.g., Apache Iceberg or Databricks Lakeflow). Validates via `spark-pipelines dry-run`.
--   For a runnable open-source Delta 4.5 + Unity Catalog version, see ../sdp-006-jde-e1-scd2/.
CREATE STREAMING TABLE f_e1_f0911_scd2_auto_cdc_sql
COMMENT 'JDE E1 F0911 SCD Type 2 history maintained via Spark 4.3 SQL AUTO CDC';

CREATE FLOW f_e1_f0911_scd2_auto_cdc_sql_flow AS
AUTO CDC INTO f_e1_f0911_scd2_auto_cdc_sql
FROM STREAM(f_e1_f0911_raw_stream)
KEYS (bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl)
SEQUENCE BY export_date
STORED AS SCD TYPE 2
TRACK HISTORY ON * EXCEPT (
    export_date,
    csv_filename,
    csv_row_num,
    extract_year,
    extract_month,
    extract_day
);
