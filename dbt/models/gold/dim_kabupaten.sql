select kabupaten_id, nama_kabupaten, nama_provinsi, pulau, latitude_tengah, longitude_tengah
from {{ ref('stg_kabupaten') }}
