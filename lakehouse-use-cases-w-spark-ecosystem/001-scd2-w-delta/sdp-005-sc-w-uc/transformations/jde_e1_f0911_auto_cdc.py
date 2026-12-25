"""Apache Spark 4.3+ Declarative Pipelines (SDP) AUTO CDC SCD Type 2 example for JDE E1 F0911.

Demonstrates ``dp.create_auto_cdc_flow`` with ``stored_as_scd_type=2`` and
``track_history_except_column_list`` so non-functional technical refreshes
(``date_upd_dw``, ``extract_date``, ``csv_filename``, ``num_lines``, ``flag_dw``) update in
place without opening spurious SCD Type 2 history intervals.

References:
- Apache Spark 4.3+ SDP Programming Guide (AUTO CDC & SCD Type 2):
  https://spark.apache.org/docs/latest/declarative-pipelines-programming-guide.html#scd-type-2-keeping-history
- Open Lakehouse / Lisa N. Cao PR commit:
  https://github.com/lisancao/spark/blob/81ebf0d04f403f7510a33ce61ad6570786981df3/docs/declarative-pipelines-programming-guide.md#scd-type-2-keeping-history

Runtime note:
- ``AUTO CDC`` requires a catalog/table provider implementing DSv2
  ``SupportsRowLevelOperations`` (such as Apache Iceberg or Databricks Lakeflow).
- Validates cleanly via ``spark-pipelines dry-run --spec spark-pipeline.yml.sample``.
"""

from pathlib import Path

import pyspark.sql.types as T
from pyspark import pipelines as dp
from pyspark.sql import DataFrame, SparkSession

F0911_INPUT_SCHEMA = T.StructType(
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

spark = SparkSession.active()


@dp.table(comment="Raw JDE E1 F0911 General Ledger streaming change log")
def f_e1_f0911_raw_stream() -> DataFrame:
    default_path = str(Path(__file__).resolve().parents[3] / "data/jde_e1/e1_f0911/init")
    source_path = spark.conf.get("jde.f0911.source_path", default_path)
    return (
        spark.readStream.format("parquet")
        .schema(F0911_INPUT_SCHEMA)
        .load(source_path)
    )


dp.create_streaming_table(
    name="f_e1_f0911_scd2_auto_cdc",
    comment="JDE E1 F0911 SCD Type 2 history maintained via Spark 4.3 AUTO CDC",
)

dp.create_auto_cdc_flow(
    target="f_e1_f0911_scd2_auto_cdc",
    source="f_e1_f0911_raw_stream",
    keys=["src_env", "gldgj", "glkco", "gldct", "gldoc", "gljeln", "gllt", "glextl"],
    sequence_by="date_upd_dw",
    stored_as_scd_type=2,
    # Technical delivery columns update the open interval without splitting SCD2 history
    track_history_except_column_list=[
        "date_upd_dw",
        "flag_dw",
        "num_lines",
        "csv_filename",
        "extract_date",
    ],
)
