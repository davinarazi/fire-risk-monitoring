select
    tanggal,
    ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'][safe_ordinal(extract(dayofweek from tanggal))] as hari,
    extract(month from tanggal) as bulan,
    extract(year from tanggal) as tahun,
    if(extract(month from tanggal) between 5 and 10, 'kemarau', 'hujan') as musim
from unnest(generate_date_array('2026-12-01', '2027-12-31')) as tanggal
