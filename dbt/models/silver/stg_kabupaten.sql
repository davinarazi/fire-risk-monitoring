select
    kabupaten_id,
    nama_kabupaten,
    nama_provinsi,
    pulau,
    latitude as latitude_tengah,
    longitude as longitude_tengah,
    st_geogfromtext(geometri, planar => true, make_valid => true) as batas_wilayah
from {{ source('raw', 'raw_batas_wilayah') }}
