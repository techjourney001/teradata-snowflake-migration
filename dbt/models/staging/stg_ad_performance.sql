-- The legacy fact table was a SET table, which discarded exact copies of a row. Snowflake keeps them,
-- so rows that were delivered twice are removed here.
select campaign_id, event_date, impressions, clicks, revenue_gbp, max(delivery) as delivery
from {{ source('raw', 'ad_performance') }}
group by campaign_id, event_date, impressions, clicks, revenue_gbp
