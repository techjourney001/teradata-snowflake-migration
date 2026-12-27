CREATE OR REPLACE TABLE converted.campaign AS
SELECT
  campaign_id,
  advertiser_id,
  channel,
  start_date,
  end_date
FROM raw.campaigns
QUALIFY
  ROW_NUMBER() OVER (PARTITION BY campaign_id ORDER BY snapshot_date DESC NULLS LAST) = 1;
