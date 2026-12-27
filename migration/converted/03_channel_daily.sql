CREATE OR REPLACE TABLE converted.channel_daily AS
SELECT
  f.event_date,
  c.channel,
  SUM(f.impressions) AS impressions,
  SUM(f.clicks) AS clicks,
  SUM(f.revenue_gbp) AS revenue_gbp,
  SUM(f.platform_fee_gbp) AS platform_fee_gbp,
  SUM(f.clicks) * 1000 / NULLIFZERO(SUM(f.impressions)) AS clicks_per_mille
FROM converted.ad_performance AS f
INNER JOIN converted.campaign AS c
  ON f.campaign_id = c.campaign_id
GROUP BY
  f.event_date,
  c.channel;
