import csv
import json
import time
import ssl
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import requests
import urllib3.util.connection

from utils.logger import get_logger

urllib3.util.connection.HAS_IPV6 = False

BASE = Path(__file__).resolve().parent.parent
WIB = ZoneInfo("Asia/Jakarta")
PER_KIRIM = 30
SUMBER = {
    "kualitas_udara": (
        ["https://air-quality-api.open-meteo.com/v1/air-quality"],
        {"hourly": "pm2_5", "past_days": 2},
    ),
    "cuaca": (
        [
            "https://historical-forecast-api.open-meteo.com/v1/forecast",
            "https://api.open-meteo.com/v1/forecast",
        ],
        {"daily": "precipitation_sum,temperature_2m_max", "past_days": 10, "forecast_days": 4},
    ),
}

log = get_logger("cuaca_udara")


class SalamRingkas(requests.adapters.HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        ctx = ssl.create_default_context()
        ctx.set_ecdh_curve("prime256v1")
        super().init_poolmanager(*args, ssl_context=ctx, **kwargs)


sesi = requests.Session()
sesi.mount("https://", SalamRingkas())


def baca_kabupaten():
    file = BASE / "data" / "raw" / "batas_wilayah" / "kabupaten.csv"
    with open(file, newline="") as f:
        return list(csv.DictReader(f))


def unduh(daftar_url, tambahan, potongan, coba=8):
    params = {
        "latitude": ",".join(k["latitude"] for k in potongan),
        "longitude": ",".join(k["longitude"] for k in potongan),
        "timezone": "Asia/Jakarta",
        "forecast_days": 1,
        **tambahan,
    }
    for ke in range(1, coba + 1):
        url = daftar_url[(ke - 1) % len(daftar_url)]
        server = urlparse(url).hostname
        try:
            r = sesi.get(url, params=params, timeout=(20, 40))
            if r.status_code == 200:
                return r.json()
            log.warning("percobaan %s ke %s gagal, status %s", ke, server, r.status_code)
        except requests.RequestException as e:
            log.warning("percobaan %s ke %s gagal, %s", ke, server, type(e).__name__)
        if ke < coba:
            time.sleep(5)
    raise RuntimeError("Open-Meteo tidak bisa diambil")


def ambil(nama):
    daftar_url, tambahan = SUMBER[nama]
    sekarang = datetime.now(WIB)
    kabupaten = baca_kabupaten()
    hasil = []
    for i in range(0, len(kabupaten), PER_KIRIM):
        potongan = kabupaten[i:i + PER_KIRIM]
        balasan = unduh(daftar_url, tambahan, potongan)
        if len(balasan) != len(potongan):
            raise RuntimeError("jumlah balasan tidak sama dengan jumlah kabupaten")
        for k, b in zip(potongan, balasan):
            hasil.append({
                "kabupaten_id": k["kabupaten_id"],
                "waktu_ambil": sekarang.isoformat(timespec="seconds"),
                "data": b,
            })
        log.info("%s: %s dari %s kabupaten", nama, len(hasil), len(kabupaten))
    folder = BASE / "data" / "raw" / nama / sekarang.strftime("%Y-%m-%d")
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / f"{nama}_{sekarang:%H%M%S}.jsonl"
    with open(file, "w") as f:
        for h in hasil:
            f.write(json.dumps(h) + "\n")
    log.info("%s kabupaten disimpan ke %s", len(hasil), file.relative_to(BASE))
    return file


def main():
    for nama in SUMBER:
        ambil(nama)


if __name__ == "__main__":
    main()