-- Advertisers with no activity in a month have no revenue. Teradata ranks them last; Snowflake would rank them first
-- without NULLS LAST.
with activity as (
    select
        c.advertiser_id,
        cast(date_trunc('month', f.event_date) as date) as month_start,
        sum(f.revenue_gbp) as revenue_gbp,
        sum(f.platform_fee_gbp) as platform_fee_gbp
    from {{ ref('ad_performance') }} f
    inner join {{ ref('stg_campaigns') }} c on f.campaign_id = c.campaign_id
    group by 1, 2
),
months as (select distinct month_start from activity)

select
    m.month_start,
    a.advertiser_id,
    r.revenue_gbp,
    r.platform_fee_gbp,
    rank() over (partition by m.month_start order by r.revenue_gbp desc nulls last) as revenue_rank
from {{ ref('stg_advertisers') }} a
cross join months m
left join activity r on r.advertiser_id = a.advertiser_id and r.month_start = m.month_start
qualify revenue_rank <= 10
