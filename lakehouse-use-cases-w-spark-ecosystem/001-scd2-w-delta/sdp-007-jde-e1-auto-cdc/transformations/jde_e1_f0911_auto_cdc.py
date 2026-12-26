"""Apache Spark 4.3+ Declarative Pipelines (SDP) AUTO CDC SCD Type 2 example for JDE E1 F0911.

Demonstrates ``dp.create_auto_cdc_flow`` with ``stored_as_scd_type=2`` and
``track_history_except_column_list`` on standard comma-delimited CSV extracts partitioned by
``bck-sys=<bck-sys-id>/extract-year=YYYY/extract-month=MM/extract-day=DD/`` so non-functional
delivery refreshes (``export_date``, ``csv_filename``, ``csv_row_num``, ``extract_year``,
``extract_month``, ``extract_day``) update in place without splitting SCD Type 2 history.

References:
- Apache Spark 4.3+ SDP Programming Guide (AUTO CDC & SCD Type 2):
  https://spark.apache.org/docs/latest/declarative-pipelines-programming-guide.html#scd-type-2-keeping-history
- Open Lakehouse / Lisa N. Cao PR commit:
  https://github.com/lisancao/spark/blob/81ebf0d04f403f7510a33ce61ad6570786981df3/docs/declarative-pipelines-programming-guide.md#scd-type-2-keeping-history

Runtime note:
- ``AUTO CDC`` requires a catalog/table provider implementing DSv2
  ``SupportsRowLevelOperations`` (such as Apache Iceberg or Databricks Lakeflow).
- Validates cleanly via ``spark-pipelines dry-run`` (including SQL companion
  ``jde_e1_f0911_auto_cdc.sql``). For a runnable open-source Delta 4.5 + Unity Catalog
  workaround, see ``../sdp-006-jde-e1-scd2/``.
"""

from pathlib import Path

import pyspark.sql.functions as F
import pyspark.sql.types as T
from pyspark import pipelines as dp
from pyspark.sql import DataFrame, SparkSession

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

spark = SparkSession.active()


@dp.table(comment="Raw JDE E1 F0911 General Ledger streaming change log (comma CSV)")
def f_e1_f0911_raw_stream() -> DataFrame:
    default_path = str(Path(__file__).resolve().parents[2] / "samples/jde_e1/e1_f0911")
    source_path = spark.conf.get("jde.f0911.source_path", default_path)
    src_path = F.col("_metadata.file_path")
    return (
        spark.readStream.format("csv")
        .option("header", "true")
        .option("sep", ",")
        .option("recursiveFileLookup", "true")
        .option("pathGlobFilter", "*.csv")
        .schema(F0911_CSV_SCHEMA)
        .load(source_path)
        .withColumn("csv_filename", F.element_at(F.split(src_path, "/"), -1))
        .withColumn("extract_year", F.regexp_extract(src_path, r"extract-year=(\d{4})", 1).cast("int"))
        .withColumn("extract_month", F.regexp_extract(src_path, r"extract-month=(\d{2})", 1).cast("int"))
        .withColumn("extract_day", F.regexp_extract(src_path, r"extract-day=(\d{2})", 1).cast("int"))
    )


dp.create_streaming_table(
    name="f_e1_f0911_scd2_auto_cdc",
    comment="JDE E1 F0911 SCD Type 2 history maintained via Spark 4.3 AUTO CDC",
)

dp.create_auto_cdc_flow(
    target="f_e1_f0911_scd2_auto_cdc",
    source="f_e1_f0911_raw_stream",
    keys=["bck_sys", "gldgj", "glkco", "gldct", "gldoc", "gljeln", "gllt", "glextl"],
    sequence_by="export_date",
    stored_as_scd_type=2,
    # Technical delivery columns update the open interval without splitting SCD2 history
    track_history_except_column_list=[
        "export_date",
        "csv_filename",
        "csv_row_num",
        "extract_year",
        "extract_month",
        "extract_day",
    ],
)
