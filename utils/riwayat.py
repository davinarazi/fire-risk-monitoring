import json
from datetime import datetime, timedelta
from pathlib import Path

from utils.github_data import unggah

FILE = Path(__file__).resolve().parent.parent / "site" / "hasil" / "riwayat.json"
SIMPAN = timedelta(days=2)


def baca_json(file):
    try:
        return json.loads(file.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def catat(sekarang, data, hasil, waktu_data, baru):
    lama = baca_json(FILE) or []
    batas = sekarang - SIMPAN
    lama = [b for b in lama if datetime.fromisoformat(b["masuk"]) >= batas]
    baris = {
        "masuk": sekarang.isoformat(timespec="seconds"),
        "data": data,
        "hasil": hasil,
        "waktu_data": waktu_data,
        "baru": baru,
    }
    isi = json.dumps([baris] + lama, ensure_ascii=False)
    FILE.write_text(isi)
    unggah(FILE.name, isi, f"Update data history {sekarang:%Y-%m-%d %H:%M}")
