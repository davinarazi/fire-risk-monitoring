import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import shapely

from ingestion.ambil_titik_panas import unduh
from utils.github_data import unggah
from utils.logger import get_logger

BASE = Path(__file__).resolve().parent.parent
BATAS = BASE / "data" / "raw" / "batas_wilayah" / "kabupaten.jsonl"
TUJUAN = BASE / "site" / "hasil" / "titik_hari_ini.json"
WIB = ZoneInfo("Asia/Jakarta")

log = get_logger("titik_terbaru")


def baca_batas():
    with open(BATAS) as f:
        baris = [json.loads(b) for b in f]
    return [b["kabupaten_id"] for b in baris], shapely.STRtree([shapely.from_wkt(b["geometri"]) for b in baris])


def pilih_titik(teks, hari, kode, pohon):
    hasil = {}
    for b in csv.DictReader(io.StringIO(teks)):
        waktu = datetime.strptime(b["acq_date"] + b["acq_time"].zfill(4), "%Y-%m-%d%H%M")
        waktu = waktu.replace(tzinfo=timezone.utc).astimezone(WIB)
        if waktu.date() != hari or b["confidence"] == "l":
            continue
        kena = pohon.query(shapely.Point(float(b["longitude"]), float(b["latitude"])), predicate="intersects")
        if len(kena) == 0:
            continue
        hasil[(b["latitude"], b["longitude"], b["acq_time"])] = {
            "kabupaten_id": min(kode[i] for i in kena),
            "latitude": float(b["latitude"]),
            "longitude": float(b["longitude"]),
            "kekuatan_mw": float(b["frp"]),
            "jam": waktu.strftime("%H:%M"),
        }
    return list(hasil.values())


def main():
    sekarang = datetime.now(WIB)
    titik = pilih_titik(unduh(), sekarang.date(), *baca_batas())
    isi = json.dumps({
        "tanggal": sekarang.date().isoformat(),
        "dicek": sekarang.isoformat(timespec="minutes"),
        "titik_panas": titik,
    })
    TUJUAN.write_text(isi)
    log.info("%s titik panas hari ini, dicek %s", len(titik), sekarang.strftime("%H.%M"))
    unggah(TUJUAN.name, isi, f"Update today's hotspots {sekarang:%Y-%m-%d %H:%M}")


if __name__ == "__main__":
    main()
