-- The SET table would keep two different rows for the same campaign and day. The merge would silently pick one,
-- so this case has to stop the build.
select campaign_id, event_date from {{ ref('stg_ad_performance') }} group by 1, 2 having count(*) > 1
