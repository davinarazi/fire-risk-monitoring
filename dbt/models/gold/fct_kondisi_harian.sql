with cuaca as (
    select
        tanggal,
        kabupaten_id,
        hujan_mm,
        suhu_maks_c,
        max(if(hujan_mm >= 1, tanggal, null)) over (partition by kabupaten_id order by tanggal) as hujan_terakhir,
        min(tanggal) over (partition by kabupaten_id) as data_pertama
    from {{ ref('stg_cuaca') }}
),

udara as (
    select date(waktu_wib) as tanggal, kabupaten_id, avg(pm25) as pm25_rata
    from {{ ref('stg_kualitas_udara') }}
    group by 1, 2
)

select
    c.tanggal,
    c.kabupaten_id,
    c.hujan_mm,
    c.suhu_maks_c,
    if(
        c.hujan_mm is null,
        null,
        coalesce(date_diff(c.tanggal, c.hujan_terakhir, day), date_diff(c.tanggal, c.data_pertama, day) + 1)
    ) as hari_tanpa_hujan,
    round(u.pm25_rata, 1) as pm25_rata
from cuaca as c
left join udara as u
    on c.kabupaten_id = u.kabupaten_id and c.tanggal = u.tanggal
where c.tanggal <= current_date('Asia/Jakarta')
