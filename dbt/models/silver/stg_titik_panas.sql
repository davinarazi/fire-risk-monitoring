with bersih as (
    select
        to_hex(md5(concat(latitude, '|', longitude, '|', acq_date, '|', acq_time, '|', satellite))) as titik_panas_id,
        datetime(
            timestamp(parse_datetime('%Y-%m-%d %H%M', concat(acq_date, ' ', lpad(acq_time, 4, '0'))), 'UTC'),
            'Asia/Jakarta'
        ) as waktu_wib,
        cast(latitude as float64) as latitude,
        cast(longitude as float64) as longitude,
        satellite as satelit_id,
        case confidence when 'l' then 'rendah' when 'n' then 'sedang' when 'h' then 'tinggi' end as keyakinan,
        cast(frp as float64) as kekuatan_mw,
        waktu_ambil
    from {{ source('raw', 'raw_titik_panas') }}
),

berkabupaten as (
    select
        b.*,
        k.kabupaten_id,
        row_number() over (
            partition by b.titik_panas_id
            order by b.waktu_ambil desc, k.kabupaten_id
        ) as urutan
    from bersih as b
    join {{ ref('stg_kabupaten') }} as k
        on st_intersects(k.batas_wilayah, st_geogpoint(b.longitude, b.latitude))
)

select
    titik_panas_id,
    kabupaten_id,
    waktu_wib,
    date(waktu_wib) as tanggal,
    latitude,
    longitude,
    satelit_id,
    keyakinan,
    kekuatan_mw,
    waktu_ambil
from berkabupaten
where urutan = 1
