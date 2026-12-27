-- The latest snapshot of each campaign
select campaign_id, advertiser_id, {{ case_blind('channel') }} as channel, start_date, end_date
from {{ source('raw', 'campaigns') }}
qualify row_number() over (partition by campaign_id order by snapshot_date desc) = 1
