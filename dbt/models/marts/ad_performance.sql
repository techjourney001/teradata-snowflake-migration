{{ config(materialized='incremental', incremental_strategy='merge', unique_key=['campaign_id', 'event_date']) }}

select
    p.campaign_id,
    p.event_date,
    p.impressions,
    p.clicks,
    p.revenue_gbp,
    {{ cast_half_even('p.revenue_gbp * a.fee_rate', 2) }} as platform_fee_gbp,
    p.delivery
from {{ ref('stg_ad_performance') }} p
inner join {{ ref('stg_campaigns') }} c on p.campaign_id = c.campaign_id
inner join {{ ref('stg_advertisers') }} a on c.advertiser_id = a.advertiser_id
{% if is_incremental() %}
-- >= rather than >, so running the same delivery again repairs it instead of skipping it
where p.delivery >= (select max(delivery) from {{ this }})
{% endif %}
