import csv
import io
import os
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv

from utils.logger import get_logger

BASE = Path(__file__).resolve().parent.parent
WIB = ZoneInfo("Asia/Jakarta")
SATELIT = "VIIRS_NOAA20_NRT"
KOTAK = "95,-6,119,6"
HARI = 2

load_dotenv(BASE / ".env")
log = get_logger("titik_panas")


def unduh(coba=3):
    kunci = os.environ["MAP_KEY"]
    url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{kunci}/{SATELIT}/{KOTAK}/{HARI}"
    for ke in range(1, coba + 1):
        try:
            r = requests.get(url, timeout=60)
            if r.status_code == 200 and r.text.startswith("latitude"):
                return r.text
            log.warning("percobaan %s gagal, status %s", ke, r.status_code)
        except requests.RequestException as e:
            log.warning("percobaan %s gagal, %s", ke, type(e).__name__)
        if ke < coba:
            time.sleep(10)
    raise RuntimeError("NASA FIRMS tidak bisa diambil")


def simpan(teks):
    sekarang = datetime.now(WIB)
    baris = list(csv.DictReader(io.StringIO(teks)))
    kolom = teks.splitlines()[0].split(",") + ["waktu_ambil"]
    folder = BASE / "data" / "raw" / "titik_panas" / sekarang.strftime("%Y-%m-%d")
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / f"titik_panas_{sekarang:%H%M%S}.csv"
    with open(file, "w", newline="") as f:
        tulis = csv.DictWriter(f, fieldnames=kolom)
        tulis.writeheader()
        for b in baris:
            tulis.writerow({**b, "waktu_ambil": sekarang.isoformat(timespec="seconds")})
    log.info("%s baris disimpan ke %s", len(baris), file.relative_to(BASE))
    return file


def main():
    log.info("mulai ambil titik panas %s hari terakhir", HARI)
    return simpan(unduh())


if __name__ == "__main__":
    main()