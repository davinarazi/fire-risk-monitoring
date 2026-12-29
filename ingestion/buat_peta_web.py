import json
from pathlib import Path

import shapely

BASE = Path(__file__).resolve().parent.parent
ASAL = BASE / "data" / "raw" / "batas_wilayah" / "kabupaten.jsonl"
TUJUAN = BASE / "site" / "hasil" / "peta.geojson"

fitur = []
for baris in open(ASAL):
    k = json.loads(baris)
    bentuk = shapely.from_wkt(k["geometri"]).simplify(0.01)
    bentuk = shapely.set_precision(bentuk, 0.001)
    fitur.append({
        "type": "Feature",
        "properties": {"id": k["kabupaten_id"]},
        "geometry": json.loads(shapely.to_geojson(bentuk)),
    })

TUJUAN.parent.mkdir(parents=True, exist_ok=True)
TUJUAN.write_text(json.dumps({"type": "FeatureCollection", "features": fitur}, separators=(",", ":")))
print(len(fitur), "kabupaten,", round(TUJUAN.stat().st_size / 1e6, 1), "MB")
