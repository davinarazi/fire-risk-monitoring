import json
import os
import sys
from pathlib import Path
from typing import Iterator, Tuple

import numpy as np
import pandas as pd
import shapely
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

os.environ["PYSPARK_PYTHON"] = sys.executable

BASE = Path(__file__).resolve().parent.parent
HISTORIS = BASE / "data" / "historis"
BATAS = BASE / "data" / "raw" / "batas_wilayah" / "kabupaten.jsonl"


def buat_spark():
    spark = (
        SparkSession.builder.appName("panas_harian")
        .master("local[*]")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.shuffle.partitions", 8)
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def buat_pencari(baris):
    kode = np.array([b["kabupaten_id"] for b in baris], dtype=object)
    batas = [b["geometri"] for b in baris]

    @F.pandas_udf("string")
    def cari_kabupaten(potongan: Iterator[Tuple[pd.Series, pd.Series]]) -> Iterator[pd.Series]:
        pohon = shapely.STRtree(shapely.from_wkt(batas))
        for lon, lat in potongan:
            i_titik, i_kab = pohon.query(shapely.points(lon, lat), predicate="intersects")
            hasil = pd.Series(kode[i_kab], index=i_titik, dtype=object).groupby(level=0).min()
            yield hasil.reindex(range(len(lon)))

    return cari_kabupaten


def main():
    spark = buat_spark()
    with open(BATAS) as f:
        cari_kabupaten = buat_pencari([json.loads(b) for b in f])

    mentah = spark.read.csv(str(HISTORIS / "titik_panas"), header=True)

    titik = (
        mentah.where("confidence != 'l'")
        .withColumn("lat", F.col("latitude").cast("double"))
        .withColumn("lon", F.col("longitude").cast("double"))
        .withColumn("waktu_utc", F.to_timestamp(F.concat("acq_date", F.lpad("acq_time", 4, "0")), "yyyy-MM-ddHHmm"))
        .withColumn("tanggal", F.to_date(F.col("waktu_utc") + F.expr("interval 7 hours")))
        .where("lat between -6 and 6 and lon between 95 and 119")
        .dropDuplicates(["lat", "lon", "waktu_utc"])
        .withColumn("kabupaten_id", cari_kabupaten("lon", "lat"))
        .where("kabupaten_id is not null")
    )

    harian = titik.groupBy("kabupaten_id", "tanggal").agg(
        F.count("*").alias("jumlah_titik"),
        F.max(F.col("frp").cast("double")).alias("kekuatan_maks_mw"),
        F.sum(F.when(F.col("type") == "0", 1).otherwise(0)).alias("jumlah_vegetasi"),
    )
    harian.write.mode("overwrite").parquet(str(HISTORIS / "olahan" / "panas_harian"))

    hasil = spark.read.parquet(str(HISTORIS / "olahan" / "panas_harian"))
    hasil.groupBy(F.year("tanggal").alias("tahun")).agg(
        F.sum("jumlah_titik").alias("titik"),
        F.count("*").alias("kabupaten_hari"),
        F.sum((F.col("jumlah_titik") >= 10).cast("int")).alias("hari_10_titik"),
    ).orderBy("tahun").show()
    hasil.orderBy(F.desc("jumlah_titik")).show(5, truncate=False)
    spark.stop()


if __name__ == "__main__":
    main()
