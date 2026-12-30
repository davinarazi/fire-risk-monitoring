with hari_terpantau as (
    select distinct tanggal
    from {{ source('raw', 'raw_titik_panas') }}
    cross join unnest([date(waktu_ambil, 'Asia/Jakarta'), date_sub(date(waktu_ambil, 'Asia/Jakarta'), interval 1 day)]) as tanggal
),

panas as (
    select tanggal, kabupaten_id, count(*) as jumlah, max(kekuatan_mw) as kekuatan_maks
    from {{ ref('fct_titik_panas') }}
    where keyakinan != 'rendah'
    group by 1, 2
),

gabung as (
    select
        k.tanggal,
        k.kabupaten_id,
        coalesce(p.jumlah, 0) as jumlah_titik_panas,
        coalesce(p.kekuatan_maks, 0) as kekuatan_maks_mw,
        k.hari_tanpa_hujan,
        k.pm25_rata,
        h.tanggal is not null and k.hari_tanpa_hujan is not null as lengkap
    from {{ ref('fct_kondisi_harian') }} as k
    left join panas as p
        on k.tanggal = p.tanggal and k.kabupaten_id = p.kabupaten_id
    left join hari_terpantau as h
        on k.tanggal = h.tanggal
    where k.tanggal >= (select min(tanggal) from hari_terpantau)
),

tiga_hari as (
    select
        *,
        sum(jumlah_titik_panas) over (
            partition by kabupaten_id
            order by tanggal
            rows between 2 preceding and current row
        ) as jumlah_titik_3_hari
    from gabung
),

poin as (
    select
        *,
        case
            when jumlah_titik_3_hari >= 50 then 80
            when jumlah_titik_3_hari >= 20 then 65
            when jumlah_titik_3_hari >= 10 then 55
            when jumlah_titik_3_hari >= 5 then 45
            when jumlah_titik_3_hari >= 3 then 35
            when jumlah_titik_3_hari >= 1 then 20
            else 0
        end as poin_titik_panas,
        case when kekuatan_maks_mw >= 50 then 10 when kekuatan_maks_mw >= 10 then 5 else 0 end as poin_kekuatan,
        case when hari_tanpa_hujan >= 7 then 10 when hari_tanpa_hujan >= 3 then 5 else 0 end as poin_kering
    from tiga_hari
),

skor as (
    select
        *,
        if(lengkap, poin_titik_panas + poin_kekuatan + poin_kering, null) as skor_risiko
    from poin
),

nilai as (
    select
        *,
        case
            when skor_risiko is null then 'Data belum lengkap'
            when skor_risiko >= 60 then 'Tinggi'
            when skor_risiko >= 40 then 'Sedang'
            else 'Rendah'
        end as status_risiko
    from skor
)

select
    tanggal,
    kabupaten_id,
    jumlah_titik_panas,
    jumlah_titik_3_hari,
    kekuatan_maks_mw,
    hari_tanpa_hujan,
    pm25_rata,
    poin_titik_panas,
    poin_kekuatan,
    poin_kering,
    skor_risiko,
    status_risiko,
    case status_risiko
        when 'Tinggi' then 'Kirim tim patroli hari ini, mulai dari titik dengan api terkuat'
        when 'Sedang' then 'Tambah patroli, siapkan air dan alat'
        when 'Rendah' then 'Pantau seperti biasa'
        else 'Cek ulang data sebelum mengambil keputusan'
    end as saran_tindakan
from nilai
