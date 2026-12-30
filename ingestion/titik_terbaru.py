import csv
import io
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import shapely

from ingestion.ambil_titik_panas import unduh
from utils.github_data import unggah
from utils.logger import get_logger
from utils.riwayat import baca_json, catat

BASE = Path(__file__).resolve().parent.parent
BATAS = BASE / "data" / "raw" / "batas_wilayah" / "kabupaten.jsonl"
TUJUAN = BASE / "site" / "hasil" / "titik_hari_ini.json"
WIB = ZoneInfo("Asia/Jakarta")
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

log = get_logger("titik_terbaru")


def baca_batas():
    with open(BATAS) as f:
        baris = [json.loads(b) for b in f]
    return [b["kabupaten_id"] for b in baris], shapely.STRtree([shapely.from_wkt(b["geometri"]) for b in baris])


def kunci(t):
    return t["tanggal"], t["jam"], t["latitude"], t["longitude"]


def pilih_titik(teks, sejak, kode, pohon):
    hasil = {}
    for b in csv.DictReader(io.StringIO(teks)):
        waktu = datetime.strptime(b["acq_date"] + b["acq_time"].zfill(4), "%Y-%m-%d%H%M")
        waktu = waktu.replace(tzinfo=timezone.utc).astimezone(WIB)
        if waktu.date() < sejak or b["confidence"] == "l":
            continue
        kena = pohon.query(shapely.Point(float(b["longitude"]), float(b["latitude"])), predicate="intersects")
        if len(kena) == 0:
            continue
        t = {
            "kabupaten_id": min(kode[i] for i in kena),
            "tanggal": waktu.date().isoformat(),
            "jam": waktu.strftime("%H:%M"),
            "latitude": float(b["latitude"]),
            "longitude": float(b["longitude"]),
            "kekuatan_mw": float(b["frp"]),
        }
        hasil[kunci(t)] = t
    return list(hasil.values())


def waktu_satelit(titik):
    per_hari = {}
    for t in titik:
        per_hari.setdefault(t["tanggal"], set()).add(t["jam"].replace(":", "."))
    bagian = []
    for hari, jam in sorted(per_hari.items()):
        h = date.fromisoformat(hari)
        bagian.append(f"{h.day} {BULAN[h.month - 1]} {', '.join(sorted(jam))}")
    return "Satelit " + "; ".join(bagian) if bagian else "-"


def main():
    sekarang = datetime.now(WIB)
    hari_ini = sekarang.date()
    titik = pilih_titik(unduh(), hari_ini - timedelta(days=1), *baca_batas())

    sebelumnya = baca_json(TUJUAN)
    pertama = sebelumnya is None or any("masuk" not in t for t in sebelumnya["titik_panas"])
    lama = {} if pertama else {kunci(t): t["masuk"] for t in sebelumnya["titik_panas"]}
    baru = [t for t in titik if kunci(t) not in lama]
    for t in titik:
        t["masuk"] = lama.get(kunci(t)) or sekarang.isoformat(timespec="seconds")

    isi = json.dumps({
        "tanggal": hari_ini.isoformat(),
        "dicek": sekarang.isoformat(timespec="minutes"),
        "titik_panas": titik,
    })
    unggah(TUJUAN.name, isi, f"Update today's hotspots {sekarang:%Y-%m-%d %H:%M}")
    TUJUAN.write_text(isi)
    log.info("%s titik panas dalam 2 hari, %s baru", len(titik), len(baru))

    kini = [t for t in titik if t["tanggal"] == hari_ini.isoformat()]
    if pertama:
        hasil = f"Titik mulai dicatat, ada {len(titik)} titik dari kemarin dan hari ini"
    elif baru:
        hasil = f"+{len(baru)} titik baru di {len({t['kabupaten_id'] for t in baru})} kabupaten"
    elif kini:
        hasil = f"Belum ada titik baru dari satelit. Masih {len(kini)} titik hari ini"
    else:
        hasil = "Belum ada titik baru dari satelit. Hari ini masih 0 titik"
    catat(sekarang, "Titik panas", hasil, waktu_satelit(baru or kini), bool(baru))


if __name__ == "__main__":
    main()
