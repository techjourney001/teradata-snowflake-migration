select advertiser_id, advertiser_name, fee_rate
from {{ source('raw', 'advertisers') }}
