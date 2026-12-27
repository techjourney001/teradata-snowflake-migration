CREATE OR REPLACE TABLE converted.ad_performance AS
SELECT
  d.campaign_id,
  d.event_date,
  d.impressions,
  d.clicks,
  d.revenue_gbp,
  CAST(d.revenue_gbp * a.fee_rate AS DECIMAL(12, 2)) AS platform_fee_gbp
FROM raw.ad_performance AS d
INNER JOIN converted.campaign AS c
  ON d.campaign_id = c.campaign_id
INNER JOIN raw.advertisers AS a
  ON c.advertiser_id = a.advertiser_id;
