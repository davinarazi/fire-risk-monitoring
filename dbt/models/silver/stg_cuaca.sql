with per_hari as (
    select
        r.kabupaten_id,
        r.waktu_ambil,
        cast(hari as date) as tanggal,
        safe_cast(json_extract_string_array(r.data, '$.daily.precipitation_sum')[safe_offset(i)] as float64) as hujan,
        safe_cast(json_extract_string_array(r.data, '$.daily.temperature_2m_max')[safe_offset(i)] as float64) as suhu
    from {{ source('raw', 'raw_cuaca') }} as r
    cross join unnest(json_extract_string_array(r.data, '$.daily.time')) as hari with offset as i
),

urut as (
    select
        *,
        row_number() over (partition by kabupaten_id, tanggal order by waktu_ambil desc) as urutan
    from per_hari
)

select
    concat(kabupaten_id, '|', cast(tanggal as string)) as cuaca_id,
    kabupaten_id,
    tanggal,
    if(hujan >= 0, hujan, null) as hujan_mm,
    suhu as suhu_maks_c,
    waktu_ambil
from urut
where urutan = 1
