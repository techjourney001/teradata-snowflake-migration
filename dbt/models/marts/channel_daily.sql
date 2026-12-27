select
    f.event_date,
    c.channel,
    sum(f.impressions) as impressions,
    sum(f.clicks) as clicks,
    sum(f.revenue_gbp) as revenue_gbp,
    sum(f.platform_fee_gbp) as platform_fee_gbp,
    {{ whole_division('sum(f.clicks) * 1000', 'sum(f.impressions)') }} as clicks_per_mille
from {{ ref('ad_performance') }} f
inner join {{ ref('stg_campaigns') }} c on f.campaign_id = c.campaign_id
group by f.event_date, c.channel
