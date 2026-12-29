select titik_panas_id, kabupaten_id, satelit_id, tanggal, waktu_wib, latitude, longitude, keyakinan, kekuatan_mw
from {{ ref('stg_titik_panas') }}
