import base64
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

from utils.logger import get_logger

API = "https://api.github.com/repos/davinarazi/fire-risk-monitoring/contents/"
CABANG = "data"

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
log = get_logger("github_data")


def unggah(nama, isi, pesan, coba=3):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        log.warning("GITHUB_TOKEN belum ada di .env, web tidak diperbarui")
        return False
    kepala = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    for ke in range(1, coba + 1):
        lama = requests.get(API + nama, headers=kepala, params={"ref": CABANG}, timeout=30)
        if lama.status_code not in (200, 404):
            raise RuntimeError(f"GitHub menolak dibaca, status {lama.status_code}")
        kirim = {
            "message": pesan,
            "content": base64.b64encode(isi.encode()).decode(),
            "branch": CABANG,
        }
        if lama.status_code == 200:
            kirim["sha"] = lama.json()["sha"]
        r = requests.put(API + nama, headers=kepala, json=kirim, timeout=30)
        if r.status_code in (200, 201):
            log.info("%s terkirim ke web", nama)
            return True
        if r.status_code != 409 or ke == coba:
            raise RuntimeError(f"GitHub menolak kiriman, status {r.status_code}")
        time.sleep(3)
