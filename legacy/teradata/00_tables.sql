-- Tables of the legacy warehouse (Teradata session mode, so character columns are NOT CASESPECIFIC).
-- SET tables silently discard a row that is an exact copy of one already in the table.

CREATE MULTISET TABLE ADS_STG.CAMPAIGN_SNAPSHOT, NO FALLBACK (
    campaign_id    CHAR(9) NOT NULL,
    advertiser_id  CHAR(8) NOT NULL,
    channel        CHAR(12),
    start_date     DATE FORMAT 'YYYY-MM-DD',
    end_date       DATE FORMAT 'YYYY-MM-DD',
    snapshot_date  DATE FORMAT 'YYYY-MM-DD'
) PRIMARY INDEX (campaign_id);

CREATE MULTISET TABLE ADS_STG.AD_PERFORMANCE_DELIVERY, NO FALLBACK (
    campaign_id  CHAR(9) NOT NULL,
    event_date   DATE FORMAT 'YYYY-MM-DD' NOT NULL,
    impressions  BIGINT,
    clicks       BIGINT,
    revenue_gbp  DECIMAL(12,2)
) PRIMARY INDEX (campaign_id, event_date);

CREATE SET TABLE ADS_DW.ADVERTISER, FALLBACK (
    advertiser_id    CHAR(8) NOT NULL,
    advertiser_name  VARCHAR(60),
    fee_rate         DECIMAL(5,4)
) UNIQUE PRIMARY INDEX (advertiser_id);

CREATE SET TABLE ADS_DW.CAMPAIGN, FALLBACK (
    campaign_id    CHAR(9) NOT NULL,
    advertiser_id  CHAR(8) NOT NULL,
    channel        CHAR(12),
    start_date     DATE FORMAT 'YYYY-MM-DD',
    end_date       DATE FORMAT 'YYYY-MM-DD'
) UNIQUE PRIMARY INDEX (campaign_id);

CREATE SET TABLE ADS_DW.AD_PERFORMANCE, FALLBACK (
    campaign_id       CHAR(9) NOT NULL,
    event_date        DATE FORMAT 'YYYY-MM-DD' NOT NULL,
    impressions       BIGINT,
    clicks            BIGINT,
    revenue_gbp       DECIMAL(12,2),
    platform_fee_gbp  DECIMAL(12,2)
) PRIMARY INDEX (campaign_id)
PARTITION BY RANGE_N (event_date BETWEEN DATE '2024-01-01' AND DATE '2025-12-31' EACH INTERVAL '1' MONTH);
