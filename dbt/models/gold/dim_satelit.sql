select distinct
    satelit_id,
    case satelit_id when 'N20' then 'NOAA-20' when 'N21' then 'NOAA-21' when 'N' then 'Suomi NPP' else satelit_id end as nama_satelit
from {{ ref('stg_titik_panas') }}
