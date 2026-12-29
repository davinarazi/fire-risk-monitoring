import csv
import json
from pathlib import Path

from shapely import make_valid, to_wkt
from shapely.geometry import shape

BASE = Path(__file__).resolve().parent.parent
FOLDER = BASE / "data" / "raw" / "batas_wilayah"

KOLOM = ["kabupaten_id", "nama_kabupaten", "nama_provinsi", "pulau", "latitude", "longitude", "geometri"]

PROVINSI = {
    "Aceh": ("Aceh", "Sumatra"),
    "North Sumatra": ("Sumatera Utara", "Sumatra"),
    "West Sumatra": ("Sumatera Barat", "Sumatra"),
    "Riau": ("Riau", "Sumatra"),
    "Riau Islands": ("Kepulauan Riau", "Sumatra"),
    "Jambi": ("Jambi", "Sumatra"),
    "South Sumatra": ("Sumatera Selatan", "Sumatra"),
    "Bangka-Belitung Islands": ("Bangka Belitung", "Sumatra"),
    "Bengkulu": ("Bengkulu", "Sumatra"),
    "Lampung": ("Lampung", "Sumatra"),
    "West Kalimantan": ("Kalimantan Barat", "Kalimantan"),
    "Central Kalimantan": ("Kalimantan Tengah", "Kalimantan"),
    "South Kalimantan": ("Kalimantan Selatan", "Kalimantan"),
    "East Kalimantan": ("Kalimantan Timur", "Kalimantan"),
    "North Kalimantan": ("Kalimantan Utara", "Kalimantan"),
}


def baca_peta(nama_file):
    with open(FOLDER / nama_file) as f:
        fitur = json.load(f)["features"]
    return [(x["properties"]["shapeName"], make_valid(shape(x["geometry"]))) for x in fitur]


def cari_provinsi(bentuk, peta_provinsi):
    luas = {nama: bentuk.intersection(p).area for nama, p in peta_provinsi}
    return max(luas, key=luas.get)


def main():
    peta_provinsi = baca_peta("provinsi.geojson")
    baris = []
    for nama, bentuk in baca_peta("kabupaten.geojson"):
        if nama.startswith("Danau"):
            continue
        asal = cari_provinsi(bentuk, peta_provinsi)
        if asal not in PROVINSI:
            continue
        provinsi, pulau = PROVINSI[asal]
        titik = bentuk.representative_point()
        kode = f"{provinsi}-{nama}".upper().replace(" ", "-")
        baris.append([kode, nama, provinsi, pulau, round(titik.y, 4), round(titik.x, 4), to_wkt(bentuk, rounding_precision=5)])

    with open(FOLDER / "kabupaten.csv", "w", newline="") as f:
        tulis = csv.writer(f)
        tulis.writerow(KOLOM[:-1])
        tulis.writerows(b[:-1] for b in sorted(baris))

    with open(FOLDER / "kabupaten.jsonl", "w") as f:
        for b in sorted(baris):
            f.write(json.dumps(dict(zip(KOLOM, b))) + "\n")
    print("jumlah kabupaten:", len(baris))


if __name__ == "__main__":
    main()