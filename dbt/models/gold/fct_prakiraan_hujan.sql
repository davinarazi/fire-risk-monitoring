select kabupaten_id, tanggal, hujan_mm, waktu_ambil
from {{ ref('stg_cuaca') }}
where tanggal > current_date('Asia/Jakarta')
