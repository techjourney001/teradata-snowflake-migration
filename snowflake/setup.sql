-- Run once in a Snowsight worksheet, as ACCOUNTADMIN. Everything the project needs, and nothing else.
use role accountadmin;

-- Smallest warehouse, stopped after a minute without queries
create warehouse if not exists ads_migration_wh
    warehouse_size = xsmall auto_suspend = 60 auto_resume = true initially_suspended = true;

-- Hard stop: the warehouse is suspended when this project has used 5 credits
create resource monitor if not exists ads_migration_limit
    with credit_quota = 5 frequency = never start_timestamp = immediately
    triggers on 75 percent do notify on 100 percent do suspend_immediate;
alter warehouse ads_migration_wh set resource_monitor = ads_migration_limit;

-- A role that owns only the project's database
create database if not exists ads_migration;
create role if not exists ads_migration;
grant ownership on database ads_migration to role ads_migration copy current grants;
grant usage, operate on warehouse ads_migration_wh to role ads_migration;
grant role ads_migration to role sysadmin;

-- A service user that signs in with a key pair: no password to store
create user if not exists ads_migration_svc
    type = service default_role = ads_migration default_warehouse = ads_migration_wh;
grant role ads_migration to user ads_migration_svc;
-- Paste the public key without its first and last line:
-- alter user ads_migration_svc set rsa_public_key = '...';
