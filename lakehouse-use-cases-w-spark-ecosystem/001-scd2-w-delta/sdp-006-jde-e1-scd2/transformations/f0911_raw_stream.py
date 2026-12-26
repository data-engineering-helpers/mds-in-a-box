"""JDE E1 F0911 Bronze streaming ingestion table for Spark 4.3 Declarative Pipelines."""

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
