import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from google.cloud import bigquery

from utils.github_data import unggah
from utils.logger import get_logger

BASE = Path(__file__).resolve().parent.parent
TUJUAN = BASE / "site" / "hasil" / "risiko.json"
WIB = ZoneInfo("Asia/Jakarta")
DATASET = "fire_risk"

log = get_logger("ekspor_web")


def tanggal_laporan(sekarang):
    return sekarang.date() if sekarang.hour >= 15 else sekarang.date() - timedelta(days=1)


def ambil(klien, sql, tanggal):
    config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("tanggal", "DATE", tanggal)]
    )
    return [dict(b) for b in klien.query(sql, job_config=config).result()]


def main():
    sekarang = datetime.now(WIB)
    tanggal = tanggal_laporan(sekarang)
    klien = bigquery.Client.from_service_account_json(BASE / "secrets" / "gcp-key.json")

    risiko = ambil(klien, f"""
        select k.nama_kabupaten, k.nama_provinsi, k.pulau, r.* except (tanggal)
        from {DATASET}.mart_risiko_harian as r
        join {DATASET}.dim_kabupaten as k on r.kabupaten_id = k.kabupaten_id
        where r.tanggal = @tanggal
        order by r.skor_risiko desc, r.jumlah_titik_panas desc, k.nama_kabupaten
    """, tanggal)
    if len(risiko) != 210:
        raise RuntimeError(f"harusnya 210 kabupaten, ternyata {len(risiko)}")

    titik = ambil(klien, f"""
        select latitude, longitude, kekuatan_mw, format_datetime('%H:%M', waktu_wib) as jam
        from {DATASET}.fct_titik_panas
        where tanggal = @tanggal and keyakinan != 'rendah'
    """, tanggal)

    TUJUAN.parent.mkdir(parents=True, exist_ok=True)
    isi = json.dumps({
        "tanggal": tanggal.isoformat(),
        "diperbarui": sekarang.isoformat(timespec="minutes"),
        "kabupaten": risiko,
        "titik_panas": titik,
    }, ensure_ascii=False)
    TUJUAN.write_text(isi)
    log.info("%s kabupaten dan %s titik panas untuk %s", len(risiko), len(titik), tanggal)
    unggah(TUJUAN.name, isi, f"Update risk data for {tanggal}")


if __name__ == "__main__":
    main()
