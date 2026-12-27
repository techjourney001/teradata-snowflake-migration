CREATE OR REPLACE TABLE converted.advertiser_monthly_top10 AS
SELECT
  m.month_start,
  a.advertiser_id,
  r.revenue_gbp,
  r.platform_fee_gbp,
  RANK() OVER (PARTITION BY m.month_start ORDER BY r.revenue_gbp DESC NULLS LAST) AS revenue_rank
FROM raw.advertisers AS a
CROSS JOIN (
  SELECT DISTINCT
    event_date - DATE_PART(DAY, event_date) + 1 AS month_start
  FROM converted.ad_performance
) AS m
LEFT JOIN (
  SELECT
    c.advertiser_id,
    f.event_date - DATE_PART(DAY, f.event_date) + 1 AS month_start,
    SUM(f.revenue_gbp) AS revenue_gbp,
    SUM(f.platform_fee_gbp) AS platform_fee_gbp
  FROM converted.ad_performance AS f
  INNER JOIN converted.campaign AS c
    ON f.campaign_id = c.campaign_id
  GROUP BY
    1,
    2
) AS r
  ON r.advertiser_id = a.advertiser_id AND r.month_start = m.month_start
QUALIFY
  revenue_rank <= 10;
