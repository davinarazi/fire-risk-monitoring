import os
import sys
from pathlib import Path

from pyspark.sql import SparkSession

os.environ["PYSPARK_PYTHON"] = sys.executable

BASE = Path(__file__).resolve().parent.parent
OLAHAN = BASE / "data" / "historis" / "olahan"

GABUNG = """
select
    c.kabupaten_id, c.tanggal, c.hari_tanpa_hujan, c.pm25_rata,
    coalesce(p.jumlah_titik, 0) as titik,
    coalesce(p.kekuatan_maks_mw, 0) as mw,
    coalesce(p.jumlah_vegetasi, 0) as vegetasi
from cuaca c
left join panas p on c.kabupaten_id = p.kabupaten_id and c.tanggal = p.tanggal
"""

JENDELA = """
select
    *,
    sum(titik) over (partition by kabupaten_id order by tanggal rows between 2 preceding and current row) as titik_3_hari,
    sum(vegetasi) over (partition by kabupaten_id order by tanggal rows between 1 following and 3 following) >= 10 as terjadi
from gabung
"""

SKOR = """
select
    year(tanggal) as tahun, tanggal, terjadi,
    case when titik >= 10 then 40 when titik >= 1 then 20 else 0 end
      + case when mw >= 50 then 20 when mw >= 10 then 10 else 0 end
      + case when hari_tanpa_hujan >= 7 then 30 when hari_tanpa_hujan >= 3 then 15 else 0 end
      + case when pm25_rata >= 55 then 10 else 0 end as skor_lama,
    case when titik_3_hari >= 50 then 80 when titik_3_hari >= 20 then 65 when titik_3_hari >= 10 then 55
         when titik_3_hari >= 5 then 45 when titik_3_hari >= 3 then 35 when titik_3_hari >= 1 then 20 else 0 end
      + case when mw >= 50 then 10 when mw >= 10 then 5 else 0 end
      + case when hari_tanpa_hujan >= 7 then 10 when hari_tanpa_hujan >= 3 then 5 else 0 end as skor_baru
from jendela
where tanggal between '2022-08-10' and '2025-12-28'
"""

NILAI = """
select
    aturan, batas,
    round(100 * sum(int(tanda and terjadi)) / sum(int(terjadi))) as tertangkap_persen,
    round(100 * sum(int(tanda and terjadi)) / sum(int(tanda))) as tanda_benar_persen,
    round(sum(int(tanda)) / count(distinct tanggal), 1) as tanda_per_hari
from (
    select tanggal, terjadi, 'lama' as aturan, batas, skor_lama >= batas as tanda
    from skor cross join (select explode(array(30, 50)) as batas) where tahun {tahun}
    union all
    select tanggal, terjadi, 'baru', batas, skor_baru >= batas
    from skor cross join (select explode(array(40, 50, 60)) as batas) where tahun {tahun}
)
group by aturan, batas
order by aturan desc, batas
"""


def main():
    spark = (
        SparkSession.builder.appName("uji_skor")
        .master("local[*]")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.shuffle.partitions", 8)
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    spark.read.parquet(str(OLAHAN / "cuaca_harian")).createOrReplaceTempView("cuaca")
    spark.read.parquet(str(OLAHAN / "panas_harian")).createOrReplaceTempView("panas")
    spark.sql(GABUNG).createOrReplaceTempView("gabung")
    spark.sql(JENDELA).createOrReplaceTempView("jendela")
    spark.sql(SKOR).cache().createOrReplaceTempView("skor")

    spark.sql("select count(*) as kabupaten_hari, sum(int(terjadi)) as kejadian from skor").show()
    print("Tahun belajar, 2022 sampai 2024")
    spark.sql(NILAI.format(tahun="<= 2024")).show()
    print("Tahun ujian, 2025")
    spark.sql(NILAI.format(tahun="= 2025")).show()
    spark.stop()


if __name__ == "__main__":
    main()
