import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import omfiles
import pandas as pd
import requests

BASE = Path(__file__).resolve().parent.parent
GUDANG = "https://openmeteo.s3.amazonaws.com/"
BLOK = 4 * 1024 * 1024
MULAI, SELESAI = pd.Timestamp("2022-01-01"), pd.Timestamp("2026-01-05")

# nama: (folder di gudang, jam per file, jarak antar titik dalam derajat, file pertama)
SUMBER = {
    "hujan": ("data/copernicus_era5/precipitation", 504, 0.25, 904),
    "pm25": ("data/cams_global/pm2_5", 217, 0.4, 2124),
}


class BacaPotongan:
    """Ambil hanya bagian file yang dibutuhkan, 4 MB sekali ambil."""

    def __init__(self):
        self.sesi = requests.Session()
        self.blok = {}

    def size(self, path):
        r = self.sesi.head(GUDANG + path, timeout=30)
        r.raise_for_status()
        return int(r.headers["Content-Length"])

    def cat_file(self, path, start=0, end=None, **_):
        awal, akhir = start // BLOK, (end - 1) // BLOK
        for i in range(awal, akhir + 1):
            if i not in self.blok:
                kepala = {"Range": f"bytes={i * BLOK}-{(i + 1) * BLOK - 1}"}
                r = self.sesi.get(GUDANG + path, headers=kepala, timeout=60)
                r.raise_for_status()
                self.blok[i] = r.content
        data = b"".join(self.blok[i] for i in range(awal, akhir + 1))
        return data[start - awal * BLOK:end - awal * BLOK]


def simpan(nama, nomor, coba=3):
    folder, jam, jarak, _ = SUMBER[nama]
    tujuan = BASE / "data" / "historis" / nama / f"{nomor}.parquet"
    if tujuan.exists():
        return 0
    baris = np.arange(round((90 - 6) / jarak), round((90 + 6) / jarak) + 1)
    kolom = np.arange(round((180 + 95) / jarak), round((180 + 119) / jarak) + 1)
    for ke in range(1, coba + 1):
        try:
            file = omfiles.OmFileReader.from_fsspec(BacaPotongan(), f"{folder}/chunk_{nomor}.om")
            isi = file[int(baris[0]):int(baris[-1]) + 1, int(kolom[0]):int(kolom[-1]) + 1, :]
            break
        except Exception:
            if ke == coba:
                raise
    waktu = pd.to_datetime(np.arange(nomor * jam, (nomor + 1) * jam) * 3600, unit="s")
    n_lat, n_lon, n_jam = isi.shape
    tabel = pd.DataFrame({
        "baris": np.repeat(baris, n_lon * n_jam).astype("int16"),
        "kolom": np.tile(np.repeat(kolom, n_jam), n_lat).astype("int16"),
        "waktu_utc": np.tile(waktu.values.astype("datetime64[ms]"), n_lat * n_lon),
        "nilai": isi.reshape(-1),
    })
    sementara = tujuan.with_suffix(".tmp")
    tabel.to_parquet(sementara, index=False)
    sementara.rename(tujuan)
    return len(tabel)


def main():
    for nama in sys.argv[1:] or SUMBER:
        _, jam, _, pertama = SUMBER[nama]
        (BASE / "data" / "historis" / nama).mkdir(parents=True, exist_ok=True)
        jam_ke = lambda t: int((t - pd.Timestamp("1970-01-01")).total_seconds() // 3600 // jam)
        nomor = range(max(pertama, jam_ke(MULAI)), jam_ke(SELESAI) + 1)
        total = 0
        with ThreadPoolExecutor(4) as pekerja:
            for i, n in enumerate(pekerja.map(lambda x: simpan(nama, x), nomor), 1):
                total += n
                if i % 10 == 0 or i == len(nomor):
                    print(f"{nama}: {i} dari {len(nomor)} file, {total:,} baris baru", flush=True)


if __name__ == "__main__":
    main()
