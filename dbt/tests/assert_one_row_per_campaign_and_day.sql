select campaign_id, event_date from {{ ref('ad_performance') }} group by 1, 2 having count(*) > 1
