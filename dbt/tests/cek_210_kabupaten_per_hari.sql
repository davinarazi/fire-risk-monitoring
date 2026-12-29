select tanggal, count(*) as baris, count(distinct kabupaten_id) as kabupaten
from {{ ref('mart_risiko_harian') }}
group by 1
having baris != 210 or kabupaten != 210
