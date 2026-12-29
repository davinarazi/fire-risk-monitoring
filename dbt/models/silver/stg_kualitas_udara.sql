with per_jam as (
    select
        r.kabupaten_id,
        r.waktu_ambil,
        parse_datetime('%Y-%m-%dT%H:%M', jam) as waktu_wib,
        safe_cast(json_extract_string_array(r.data, '$.hourly.pm2_5')[safe_offset(i)] as float64) as pm
    from {{ source('raw', 'raw_kualitas_udara') }} as r
    cross join unnest(json_extract_string_array(r.data, '$.hourly.time')) as jam with offset as i
),

urut as (
    select
        *,
        row_number() over (partition by kabupaten_id, waktu_wib order by waktu_ambil desc) as urutan
    from per_jam
)

select
    concat(kabupaten_id, '|', cast(waktu_wib as string)) as udara_id,
    kabupaten_id,
    waktu_wib,
    if(pm >= 0, pm, null) as pm25,
    waktu_ambil
from urut
where urutan = 1
