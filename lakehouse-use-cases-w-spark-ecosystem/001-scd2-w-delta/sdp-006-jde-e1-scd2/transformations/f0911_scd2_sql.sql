-- JDE E1 F0911 coalesced SCD Type 2 Materialized View in Spark SQL
-- (Open-source Spark 4.3 + Delta 4.5 + Unity Catalog workaround for AUTO CDC)
CREATE MATERIALIZED VIEW f_e1_f0911_scd2_sql_mv
COMMENT 'JDE E1 F0911 coalesced SCD Type 2 history (SQL Materialized View for OSS Delta)'
AS
WITH dedup_per_ts AS (
    SELECT
        bck_sys,
        gldgj,
        glkco,
        gldct,
        gldoc,
        gljeln,
        gllt,
        glextl,
        glaid,
        glaa,
        glcrcd,
        glpost,
        glre,
        glpo,
        glfy,
        glpn,
        export_date,
        csv_row_num,
        csv_filename,
        extract_year,
        extract_month,
        extract_day,
        STRUCT(glaid, glaa, glcrcd, glpost, glre, glpo, glfy, glpn) AS func_payload,
        ROW_NUMBER() OVER (
            PARTITION BY bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl, export_date
            ORDER BY csv_filename DESC, csv_row_num DESC
        ) AS rn_ts
    FROM f_e1_f0911_raw_stream
),
ordered_events AS (
    SELECT
        *,
        LAG(func_payload) OVER (
            PARTITION BY bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl
            ORDER BY export_date ASC
        ) AS prev_func_payload
    FROM dedup_per_ts
    WHERE rn_ts = 1
),
version_groups AS (
    SELECT
        *,
        SUM(
            CASE
                WHEN prev_func_payload IS NULL OR NOT (func_payload <=> prev_func_payload) THEN 1
                ELSE 0
            END
        ) OVER (
            PARTITION BY bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl
            ORDER BY export_date ASC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS version_seq
    FROM ordered_events
),
coalesced AS (
    SELECT
        bck_sys,
        gldgj,
        glkco,
        gldct,
        gldoc,
        gljeln,
        gllt,
        glextl,
        glaid,
        glaa,
        glcrcd,
        glpost,
        glre,
        glpo,
        glfy,
        glpn,
        export_date,
        csv_row_num,
        csv_filename,
        extract_year,
        extract_month,
        extract_day,
        MIN(export_date) OVER (
            PARTITION BY bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl, version_seq
        ) AS __START_AT,
        COUNT(*) OVER (
            PARTITION BY bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl, version_seq
        ) AS update_count,
        ROW_NUMBER() OVER (
            PARTITION BY bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl, version_seq
            ORDER BY export_date DESC
        ) AS rn_ver
    FROM version_groups
),
version_rows AS (
    SELECT
        bck_sys,
        gldgj,
        date_add(
            make_date(1900 + CAST(FLOOR(gldgj / 1000) AS INT), 1, 1),
            CAST(gldgj % 1000 AS INT) - 1
        ) AS iso_gldgj,
        glkco,
        gldct,
        gldoc,
        gljeln,
        gllt,
        glextl,
        glaid,
        glaa,
        glcrcd,
        glpost,
        glre,
        glpo,
        glfy,
        glpn,
        __START_AT,
        LEAD(__START_AT) OVER (
            PARTITION BY bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl
            ORDER BY __START_AT ASC
        ) AS __END_AT,
        update_count,
        export_date,
        csv_row_num,
        csv_filename,
        extract_year,
        extract_month,
        extract_day
    FROM coalesced
    WHERE rn_ver = 1
)
SELECT
    bck_sys,
    gldgj,
    iso_gldgj,
    glkco,
    gldct,
    gldoc,
    gljeln,
    gllt,
    glextl,
    glaid,
    glaa,
    glcrcd,
    glpost,
    glre,
    glpo,
    glfy,
    glpn,
    __START_AT,
    __END_AT,
    (__END_AT IS NULL) AS is_latest,
    update_count,
    export_date,
    csv_row_num,
    csv_filename,
    extract_year,
    extract_month,
    extract_day
FROM version_rows
