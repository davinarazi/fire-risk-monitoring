with bulanan as (
    select date_trunc(tanggal, month) as bulan, kabupaten_id, sum(jumlah_titik_panas) as jumlah_titik_panas
    from {{ ref('mart_risiko_harian') }}
    group by 1, 2
),

lalu as (
    select
        *,
        lag(jumlah_titik_panas) over (partition by kabupaten_id order by bulan) as bulan_lalu
    from bulanan
)

select
    bulan,
    kabupaten_id,
    jumlah_titik_panas,
    round(safe_divide(jumlah_titik_panas - bulan_lalu, bulan_lalu) * 100, 1) as perubahan_persen
from lalu
