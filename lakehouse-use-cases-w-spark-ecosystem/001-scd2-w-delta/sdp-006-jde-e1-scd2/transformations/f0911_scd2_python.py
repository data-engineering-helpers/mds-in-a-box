"""JDE E1 F0911 coalesced SCD Type 2 Materialized View in Python (OSS Spark 4.3 + Delta 4.5 workaround).

Open-source Delta Lake 4.5.0 ``DeltaTableV2`` does not yet implement DSv2
``SupportsRowLevelOperations`` required by Spark 4.3 ``AUTO CDC``. Reading the Bronze
streaming table into a Materialized View reproduces exact coalesced SCD Type 2 semantics
(``__START_AT``, ``__END_AT``, ``is_latest``, technical metadata updated in place without
splitting history) and runs end-to-end on Spark Connect + Delta Lake + Unity Catalog.
"""

import pyspark.sql.functions as F
from pyspark import pipelines as dp
from pyspark.sql import DataFrame, SparkSession, Window

KEY_COLUMNS = ["bck_sys", "gldgj", "glkco", "gldct", "gldoc", "gljeln", "gllt", "glextl"]
FUNCTIONAL_COLUMNS = ["glaid", "glaa", "glcrcd", "glpost", "glre", "glpo", "glfy", "glpn"]

spark = SparkSession.active()


@dp.materialized_view(
    name="f_e1_f0911_scd2_py_mv",
    comment="JDE E1 F0911 coalesced SCD Type 2 history (Python Materialized View for OSS Delta)",
)
def f_e1_f0911_scd2_py_mv() -> DataFrame:
    raw = spark.read.table("f_e1_f0911_raw_stream")

    ts_window = Window.partitionBy(*KEY_COLUMNS, "export_date").orderBy(
        F.col("csv_filename").desc(), F.col("csv_row_num").desc()
    )
    key_order = Window.partitionBy(*KEY_COLUMNS).orderBy(F.col("export_date").asc())

    deduped = (
        raw.withColumn("_rn_ts", F.row_number().over(ts_window))
        .filter(F.col("_rn_ts") == 1)
        .withColumn("_func_payload", F.struct(*FUNCTIONAL_COLUMNS))
    )

    ordered = deduped.withColumn("_prev_func", F.lag("_func_payload").over(key_order)).withColumn(
        "_is_new_version",
        F.when(
            F.col("_prev_func").isNull() | (~F.col("_func_payload").eqNullSafe(F.col("_prev_func"))),
            1,
        ).otherwise(0),
    )

    grouped = ordered.withColumn(
        "_version_seq",
        F.sum("_is_new_version").over(
            key_order.rowsBetween(Window.unboundedPreceding, Window.currentRow)
        ),
    )

    version_partition = Window.partitionBy(*KEY_COLUMNS, "_version_seq")
    version_latest = version_partition.orderBy(F.col("export_date").desc())

    coalesced = (
        grouped.withColumn("__START_AT", F.min("export_date").over(version_partition))
        .withColumn("update_count", F.count(F.lit(1)).over(version_partition))
        .withColumn("_rn_ver", F.row_number().over(version_latest))
        .filter(F.col("_rn_ver") == 1)
    )

    scd2_order = Window.partitionBy(*KEY_COLUMNS).orderBy(F.col("__START_AT").asc())
    iso_gldgj = F.date_add(
        F.make_date(1900 + F.floor(F.col("gldgj") / 1000).cast("int"), F.lit(1), F.lit(1)),
        (F.col("gldgj") % 1000).cast("int") - 1,
    )

    return (
        coalesced.withColumn("iso_gldgj", iso_gldgj)
        .withColumn("__END_AT", F.lead("__START_AT").over(scd2_order))
        .withColumn("is_latest", F.col("__END_AT").isNull())
        .select(
            *KEY_COLUMNS[:2],
            "iso_gldgj",
            *KEY_COLUMNS[2:],
            *FUNCTIONAL_COLUMNS,
            "__START_AT",
            "__END_AT",
            "is_latest",
            "update_count",
            "export_date",
            "csv_row_num",
            "csv_filename",
            "extract_year",
            "extract_month",
            "extract_day",
        )
    )
