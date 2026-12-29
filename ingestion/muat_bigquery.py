import csv
import json
from pathlib import Path

from google.api_core.exceptions import NotFound
from google.cloud import bigquery

from utils.logger import get_logger

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
CATATAN = BASE / "data" / "loaded"
DATASET = "fire_risk"

KOLOM_API = {"kabupaten_id": "STRING", "waktu_ambil": "TIMESTAMP", "data": "STRING"}
TITIK_PANAS = [
    "latitude", "longitude", "bright_ti4", "scan", "track", "acq_date", "acq_time",
    "satellite", "instrument", "confidence", "version", "bright_ti5", "frp", "daynight",
]
TABEL = {
    "raw_titik_panas": (
        "titik_panas/*/*.csv",
        {**{k: "STRING" for k in TITIK_PANAS}, "waktu_ambil": "TIMESTAMP"},
        "WRITE_APPEND",
    ),
    "raw_cuaca": ("cuaca/*/*.jsonl", KOLOM_API, "WRITE_APPEND"),
    "raw_kualitas_udara": ("kualitas_udara/*/*.jsonl", KOLOM_API, "WRITE_APPEND"),
    "raw_batas_wilayah": (
        "batas_wilayah/kabupaten.jsonl",
        {
            "kabupaten_id": "STRING", "nama_kabupaten": "STRING", "nama_provinsi": "STRING",
            "pulau": "STRING", "latitude": "FLOAT64", "longitude": "FLOAT64", "geometri": "STRING",
        },
        "WRITE_TRUNCATE",
    ),
}

log = get_logger("muat_bigquery")


def baca(file):
    with open(file, newline="") as f:
        if file.suffix == ".csv":
            return list(csv.DictReader(f))
        baris = [json.loads(x) for x in f]
    for b in baris:
        if "data" in b:
            b["data"] = json.dumps(b["data"])
    return baris


def tabel_ada(klien, nama):
    try:
        klien.get_table(f"{klien.project}.{DATASET}.{nama}")
        return True
    except NotFound:
        return False


def muat(klien, lokasi, nama):
    pola, kolom, mode = TABEL[nama]
    catatan = CATATAN / f"{nama}.json"
    sudah = set()
    if catatan.exists() and tabel_ada(klien, nama):
        sudah = set(json.loads(catatan.read_text()))

    semua = {f"{f.relative_to(RAW)}|{f.stat().st_size}": f for f in sorted(RAW.glob(pola))}
    baru = [k for k in semua if k not in sudah]
    if not baru:
        log.info("%s: tidak ada file baru", nama)
        return 0

    baris = [b for k in baru for b in baca(semua[k])]
    if baris:
        klien.load_table_from_json(
            baris,
            f"{klien.project}.{DATASET}.{nama}",
            location=lokasi,
            job_config=bigquery.LoadJobConfig(
                schema=[bigquery.SchemaField(k, t) for k, t in kolom.items()],
                write_disposition=mode,
            ),
        ).result()

    CATATAN.mkdir(parents=True, exist_ok=True)
    catatan.write_text(json.dumps(sorted(semua)))
    log.info("%s: %s baris dari %s file baru", nama, len(baris), len(baru))
    return len(baris)


def main():
    klien = bigquery.Client.from_service_account_json(BASE / "secrets" / "gcp-key.json")
    lokasi = klien.get_dataset(DATASET).location
    for nama in TABEL:
        muat(klien, lokasi, nama)


if __name__ == "__main__":
    main()