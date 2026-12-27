# Teradata to Snowflake Migration, Reconciled to the Penny

> **Personal project.** Converts a small advertising warehouse from Teradata SQL to dbt models for Snowflake, then compares every row and column with the legacy results. The data is simulated, and there is no real Teradata system behind it: the legacy results come from a Python emulator of documented Teradata behaviour.
>
> **Status:** verified on DuckDB, locally and in CI. The Snowflake setup, loading and dbt target are written but have not been run on a Snowflake account yet.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Snowflake](https://img.shields.io/badge/Snowflake-29B5E8?logo=snowflake&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-FF694B?logo=dbt&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-FFF000?logo=duckdb&logoColor=black)
![CI](../../actions/workflows/ci.yml/badge.svg)

## The Problem

Converting the SQL is the easy part. A converted query can run without an error and still return other numbers, because Teradata and Snowflake treat duplicates, letter case, rounding, division and `NULL` differently. This project measures that, fixes it, and proves the result.

## Results

Measured on DuckDB after both deliveries, compared with the legacy results:

| Table | Rows | Straight conversion | dbt models |
|---|---|---|---|
| `ad_performance` | 13,548 | 62 extra rows, 439 rows different | **0 differences** |
| `channel_daily` | 1,456 | 1,994 extra rows, all 1,456 rows different | **0 differences** |
| `advertiser_monthly_top10` | 120 | 2 missing, 2 unexpected, 87 rows different | **0 differences** |

- **Totals are not enough.** With only the letter-case fix missing, total revenue matches exactly, yet the channel report has 3,450 rows instead of 1,456.
- **Small errors hide.** The rounding difference is 1p on 439 of 13,548 fees: £4.39 in total.

All five differences, their measured effect and the fix: [docs/differences.md](docs/differences.md).

## How It Works

```mermaid
flowchart LR
    X[Extracts<br/>history + December] --> R[(raw)]
    R --> S[dbt staging<br/>deduplicate, latest snapshot] --> M[(dbt marts<br/>incremental merge)]
    L[Legacy Teradata SQL] -->|sqlglot| C[(converted<br/>straight conversion)]
    R --> C
    X --> E[Teradata emulator<br/>plain Python] --> B[Legacy results]
    M --> Q{Reconcile<br/>every row and column}
    C --> Q
    B --> Q
```

1. **History load.** Everything up to November 2024 is loaded, built and reconciled.
2. **Parallel run.** December arrives as a second delivery, including rows already sent in November. dbt merges it, and the result is reconciled again.
3. **Straight conversion.** The legacy jobs, converted automatically, run on the same data to show what would have gone wrong.

- **Two targets, one set of models.** The dbt models are written for Snowflake and also run on DuckDB, so CI can check them without an account. Only the rounding macro differs per engine.
- **Independent check.** The emulator shares no code with the models, so an error in one does not hide in the other.
- **Safe to run again.** Loading a delivery twice replaces it, and the merge does not duplicate rows.
- **Cost control designed in.** The Snowflake setup uses an X-Small warehouse, suspended after 60 seconds, with a hard stop at 5 credits.

## Project Structure

```
├── legacy/
│   ├── teradata/          # The legacy tables and BTEQ jobs
│   └── emulator.py        # What those jobs would have produced
├── migration/converted/   # The same jobs after automatic conversion
├── dbt/                   # The migrated models, macros and tests
├── snowflake/setup.sql    # Warehouse, credit limit, role and service user
├── src/
│   ├── generate_data.py   # Simulated extracts
│   ├── convert.py         # Teradata SQL to Snowflake SQL
│   ├── warehouse.py       # Loading, for DuckDB and Snowflake
│   ├── reconcile.py       # Row-by-row comparison
│   └── pipeline.py        # Runs everything
├── tests/                 # 18 tests: emulator, converter, loader, reconciliation
├── data/                  # Extracts and legacy results
└── results/               # The reconciliation report of the last run
```

## Run It

No account needed (Python 3.11):

```bash
pip install -r requirements-dev.txt
pytest
python -m src.pipeline
```

### Run It on Snowflake

Not tested on a Snowflake account yet.

1. Create a key pair outside the repository:
   ```bash
   openssl genrsa 2048 | openssl pkcs8 -topk8 -nocrypt -inform PEM -out ~/.snowflake/ads_migration.p8
   openssl rsa -in ~/.snowflake/ads_migration.p8 -pubout
   ```
2. Run [snowflake/setup.sql](snowflake/setup.sql) in Snowsight and set the public key on the service user.
3. Set `SNOWFLAKE_ACCOUNT` (`organisation-account`), `SNOWFLAKE_USER=ads_migration_svc` and `SNOWFLAKE_PRIVATE_KEY_PATH`, then:
   ```bash
   python -m src.pipeline --target snowflake
   ```

## Limitations

- **Snowflake run pending.** DuckDB follows the Snowflake behaviour that matters here (duplicates, letter case, rounding, division), but only a run on Snowflake can confirm it.
- **Emulated source.** The emulator covers only the Teradata behaviour these jobs use. In a real migration the legacy results would be exported from Teradata itself.
- **Small data.** About 13,600 rows, so this shows correctness, not performance or cost at scale.
- **Four jobs.** Stored procedures, macros and security roles are not covered.
