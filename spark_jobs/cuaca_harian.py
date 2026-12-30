import os
import sys
from pathlib import Path

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

os.environ["PYSPARK_PYTHON"] = sys.executable

BASE = Path(__file__).resolve().parent.parent
HISTORIS = BASE / "data" / "historis"
KABUPATEN = BASE / "data" / "raw" / "batas_wilayah" / "kabupaten.csv"


def buat_spark():
    spark = (
        SparkSession.builder.appName("cuaca_harian")
        .master("local[*]")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.driver.memory", "4g")
        .config("spark.sql.shuffle.partitions", 8)
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def per_hari(spark, nama, jarak, hitung):
    kabupaten = spark.read.csv(str(KABUPATEN), header=True).select(
        "kabupaten_id",
        F.round((F.col("latitude").cast("double") + 90) / jarak).cast("short").alias("baris"),
        F.round((F.col("longitude").cast("double") + 180) / jarak).cast("short").alias("kolom"),
    )
    return (
        spark.read.parquet(str(HISTORIS / nama))
        .join(F.broadcast(kabupaten), ["baris", "kolom"])
        .withColumn("tanggal", F.to_date(F.col("waktu_utc") + F.expr("interval 7 hours")))
        .groupBy("kabupaten_id", "tanggal")
        .agg(hitung("nilai").alias(nama), F.count("nilai").alias("jam"))
        .where("jam = 24")
        .drop("jam")
    )


def main():
    spark = buat_spark()
    hujan = per_hari(spark, "hujan", 0.25, F.sum)
    pm25 = per_hari(spark, "pm25", 0.4, F.avg)

    urut = Window.partitionBy("kabupaten_id").orderBy("tanggal")
    harian = (
        hujan.join(pm25, ["kabupaten_id", "tanggal"], "left")
        .withColumn("hujan", F.round("hujan", 1))
        .withColumn("hujan_terakhir", F.max(F.when(F.col("hujan") >= 1, F.col("tanggal"))).over(urut))
        .withColumn("hari_tanpa_hujan", F.datediff("tanggal", "hujan_terakhir"))
        .select(
            "kabupaten_id", "tanggal",
            F.col("hujan").alias("hujan_mm"),
            "hari_tanpa_hujan",
            F.round("pm25", 1).alias("pm25_rata"),
        )
    )
    tujuan = str(HISTORIS / "olahan" / "cuaca_harian")
    harian.write.mode("overwrite").parquet(tujuan)

    hasil = spark.read.parquet(tujuan)
    hasil.groupBy(F.year("tanggal").alias("tahun")).agg(
        F.count("*").alias("baris"),
        F.countDistinct("kabupaten_id").alias("kabupaten"),
        F.round(F.avg("hujan_mm"), 1).alias("rata_hujan_mm"),
        F.max("hari_tanpa_hujan").alias("kering_terlama"),
        F.round(F.avg("pm25_rata"), 1).alias("rata_pm25"),
    ).orderBy("tahun").show()
    spark.stop()


if __name__ == "__main__":
    main()
