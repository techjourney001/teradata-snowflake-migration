# Teradata to Snowflake Migration

**An advertising warehouse moved from Teradata SQL to dbt models for Snowflake, and reconciled with the legacy results to the penny.**
It shows where converted SQL silently returns other numbers, fixes it, and proves the result. All data is simulated.

[![CI](https://github.com/techjourney001/teradata-snowflake-migration/actions/workflows/ci.yml/badge.svg)](https://github.com/techjourney001/teradata-snowflake-migration/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

![Snowflake](https://img.shields.io/badge/Snowflake-29B5E8?style=for-the-badge&logo=snowflake&logoColor=white)
![Teradata](https://img.shields.io/badge/Teradata-F37440?style=for-the-badge&logo=teradata&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-FF694B?style=for-the-badge&logo=dbt&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-4479A1?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-FFF000?style=for-the-badge&logo=duckdb&logoColor=black)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)

> Inspired by my professional experience at a large e-commerce company, where I worked with advertising data and migrated data from Teradata to a big data platform.
> This is an independent project: it contains no company code, data or internal designs. There is no Teradata system behind it; the legacy results come from an emulator of documented Teradata behaviour.
>
> **Status:** verified on DuckDB, locally and in CI. The Snowflake setup, loading and dbt target are written but have not been run on a Snowflake account yet.

## Highlights

| | |
|---|---|
| **0 differences** | Every row and column of three tables matches the legacy results, after the history load and after the parallel run. |
| **Five silent traps** | Duplicates, letter case, rounding, division and `NULL` order: [each one measured, explained and fixed](docs/differences.md). |
| **Totals are not enough** | With only the letter-case fix missing, total revenue is still exact, but the channel report has 3,450 rows instead of 1,456. |
| **Independent check** | The emulator shares no code with the dbt models, so an error in one does not hide in the other. |
| **Portable by design** | One `--target` option chooses the warehouse, and the source and target can both be [replaced](#swap-a-platform). |
| **Planned like a real migration** | A [cutover plan](docs/cutover_plan.md) with phases, go or no-go criteria and a way back. |

---

## The business problem

A company retires its Teradata warehouse. Finance and advertisers will compare the new reports with the old ones, and one unexplained penny costs trust. Converting the SQL is the easy part: a converted query can run without an error and still return other numbers, because the two systems treat the same SQL differently.

The questions are which numbers change, why, and how to prove that none are left.

---

## Architecture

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
2. **Parallel run.** December arrives as a second delivery, with some rows that were already sent in November. dbt merges it, and the result is reconciled again.
3. **Straight conversion.** The legacy jobs, converted automatically with sqlglot, run on the same data to show what would have gone wrong.

---

## Results

Measured on DuckDB after both deliveries, compared with the legacy results. Full report: [`results/duckdb.json`](results/duckdb.json).

| Table | Rows | Straight conversion | dbt models |
|---|---|---|---|
| `ad_performance` | 13,548 | 62 extra rows, 439 rows different | **0 differences** |
| `channel_daily` | 1,456 | 1,994 extra rows, all 1,456 rows different | **0 differences** |
| `advertiser_monthly_top10` | 120 | 2 missing, 2 unexpected, 87 rows different | **0 differences** |

What each difference costs if it is the only one missed:

| Difference | Effect |
|---|---|
| Teradata `SET` tables discard repeated rows | 62 extra rows, revenue £39,806.03 too high |
| Teradata ignores letter case and trailing spaces | Totals correct, channel report split into 3,450 rows |
| `CAST` rounds an exact half to the even digit | 439 fees 1p too high, £4.39 in total |
| `BIGINT / BIGINT` is truncated | All 1,456 click rates different |
| `NULL` sorts lowest | Every real top-10 row replaced by an advertiser with no revenue |

---

## Testing and CI

Every pull request runs [`ci.yml`](.github/workflows/ci.yml):

| Check | What it covers |
|---|---|
| `ruff check` | Python code style and errors |
| 18 pytest tests | The emulated Teradata behaviour, the converter, repeated loading, and the reconciliation itself: it must report one penny, one missing row and one split group |
| dbt tests | One row per campaign and day, known channels, valid campaigns, no conflicting deliveries |
| Full migration | Both deliveries on DuckDB. The run fails if a single value differs |

---

## Run it

No account needed (Python 3.11):

```bash
pip install -r requirements-dev.txt
pytest
python -m ads_migration.pipeline
```

<details>
<summary>Run it on Snowflake (not tested on an account yet)</summary>

1. Create a key pair outside the repository:
   ```bash
   openssl genrsa 2048 | openssl pkcs8 -topk8 -nocrypt -inform PEM -out ~/.snowflake/ads_migration.p8
   openssl rsa -in ~/.snowflake/ads_migration.p8 -pubout
   ```
2. Run [snowflake/setup.sql](snowflake/setup.sql) in Snowsight and set the public key on the service user. The script creates an X-Small warehouse that is suspended after 60 seconds and has a hard stop at 5 credits.
3. Set `SNOWFLAKE_ACCOUNT` (`organisation-account`), `SNOWFLAKE_USER=ads_migration_svc` and `SNOWFLAKE_PRIVATE_KEY_PATH`, then:
   ```bash
   python -m ads_migration.pipeline --target snowflake
   ```

</details>

---

## Engineering standards

An independent project, built to the standards of a production system. Each one can be checked in this repository.

| Standard | How it is applied | Evidence |
|---|---|---|
| **Code quality** | Linting on every pull request, a standard Python package, pinned dependencies | [`ci.yml`](.github/workflows/ci.yml), [`pyproject.toml`](pyproject.toml) |
| **Change control** | `main` is protected: a change needs a pull request and a full reconciliation without differences | [`CONTRIBUTING.md`](CONTRIBUTING.md) |
| **Security** | Key-pair sign-in, no stored passwords, a role that owns only this database, secret scanning | [`SECURITY.md`](SECURITY.md), [`setup.sql`](snowflake/setup.sql) |
| **Data quality** | dbt tests, and a comparison of every value with an independent source | [`reconcile.py`](src/ads_migration/reconcile.py), [report](results/duckdb.json) |
| **Cost control** | Smallest warehouse, automatic suspension, a hard credit limit | [`setup.sql`](snowflake/setup.sql) |
| **Migration governance** | Phases, go or no-go criteria, risks and a way back | [`cutover_plan.md`](docs/cutover_plan.md) |

<details>
<summary>References</summary>

- Teradata and Snowflake behaviour: the sources are listed in [`differences.md`](docs/differences.md#sources)
- Snowflake: [key-pair authentication](https://docs.snowflake.com/en/user-guide/key-pair-auth), [resource monitors](https://docs.snowflake.com/en/user-guide/resource-monitors)
- dbt: [how to structure a project](https://docs.getdbt.com/best-practices/how-we-structure/1-guide-overview), [supported platforms](https://docs.getdbt.com/docs/supported-data-platforms)
- Python: [`src` layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)
- GitHub: [secure use of Actions](https://docs.github.com/en/actions/reference/security/secure-use)

</details>

---

## Swap a platform

The method is the same for any warehouse migration: convert, run in parallel, compare every value. Platform details are kept in four places:

- `Warehouse` in `warehouse.py` is one small interface (`query`, `run`, `load`) over every engine
- `dbt/profiles.yml` has one entry for each target
- a dbt macro with a version for each engine handles rounding, which is where the engines differ most
- `convert.py` sets the SQL dialects to read and write

```mermaid
flowchart LR
    SO["<b>Source</b><br/>Teradata<br/>⇄ Oracle · SQL Server<br/>Amazon Redshift"]:::design --> CORE
    EX["<b>Extract files</b><br/>Local folder<br/>⇄ S3 · Azure Blob<br/>Google Cloud Storage"]:::design --> CORE
    CORE["<b>Migration method</b><br/>convert, run in parallel,<br/>compare every value<br/><i>stays the same</i>"]:::core
    CORE --> W{{"<b>Warehouse interface</b><br/>--target"}}:::core
    W --> DU["<b>DuckDB</b><br/>runs in CI"]:::verified
    W --> SN["<b>Snowflake</b><br/>written, not run yet"]:::design
    W --> OT["<b>BigQuery · Redshift<br/>Databricks SQL</b><br/>four steps to add"]:::design
    classDef core fill:#1f4e79,stroke:#1f4e79,color:#ffffff
    classDef verified fill:#d9f2e3,stroke:#1a7f37,stroke-width:2px,color:#10331c
    classDef design fill:#f3f4f6,stroke:#6b7280,stroke-dasharray:5 4,color:#1f2937
```

Blue: stays the same. Green: verified, at least one of the options has been run. Grey, dashed: by design, not run yet.

| Layer | Used here | Can switch to | How to switch | Status |
|---|---|---|---|---|
| **Target** | DuckDB | Snowflake | `--target snowflake` | DuckDB **verified** in CI; Snowflake written, not run yet |
| **Target** | DuckDB, Snowflake | BigQuery, Databricks SQL, Amazon Redshift | The four steps below | *By design* |
| **Source** | Teradata | Oracle, SQL Server, Amazon Redshift | Change the dialect and the script clean-up in `convert.py` ([sqlglot](https://github.com/tobymao/sqlglot) reads all three). For a real system, export its results to `data/legacy_results` in place of the emulator's | *By design* |
| **Extract files** | Local folder, loaded to a Snowflake stage | Amazon S3, Azure Blob Storage, Google Cloud Storage | Make `raw.extracts` an external stage and remove the `put` in `warehouse.py` | *By design* |
| **Reconciliation** | Every row and column | Nothing to switch | It compares plain rows from `query()`, so it works with any engine | **Verified** on DuckDB |

**Verified** means it has been run. *By design* means the switching point exists, but that platform has not been run yet.

**Add a warehouse in four steps**, for example BigQuery:

1. Add its adapter to `requirements.txt` and an entry to `dbt/profiles.yml`.
2. Add its connection, column types and file load to `Warehouse`, and its name to `--target` in `pipeline.py`.
3. Add its version of the rounding macro, `bigquery__cast_half_even`. BigQuery has [`ROUND_HALF_EVEN`](https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/mathematical_functions), Databricks has [`bround`](https://docs.databricks.com/aws/en/sql/language-manual/functions/bround).
4. Set the output dialect in `convert.py`, run the pipeline, and let the reconciliation show any difference that is left.

---

## Design choices and limits

| Choice | Why |
|---|---|
| Compare every value, not samples or totals | Two of the five differences are invisible, or almost invisible, in the totals |
| One set of dbt models for two targets | CI can check them without a Snowflake account. Only the rounding macro differs per engine |
| Behaviour fixes are named macros | `case_blind`, `cast_half_even` and `whole_division` say why the code is there |
| A conflict stops the build | Two different rows for one campaign and day would make the merge choose one silently |
| DuckDB results only, so far | DuckDB follows the Snowflake behaviour that matters here, but only a run on Snowflake can confirm it |
| Emulated source | The emulator covers only the behaviour these four jobs use. A real migration would export the results from Teradata |
| About 13,600 rows | It shows correctness, not performance or cost at scale |

---

## Project structure

```
teradata-snowflake-migration/
├── legacy/teradata/            # The legacy tables and BTEQ jobs
├── migration/converted/        # The same jobs after automatic conversion
├── dbt/                        # The migrated models, macros and tests
├── snowflake/setup.sql         # Warehouse, credit limit, role and service user
├── src/ads_migration/
│   ├── generate_data.py        # Simulated extracts
│   ├── legacy_emulator.py      # What the legacy jobs would have produced
│   ├── convert.py              # Teradata SQL → Snowflake SQL
│   ├── warehouse.py            # Loading, for DuckDB and Snowflake
│   ├── reconcile.py            # Row-by-row comparison
│   └── pipeline.py             # Runs everything
├── tests/
├── data/                       # Extracts and legacy results
├── results/                    # The reconciliation report of the last run
└── docs/                       # Behaviour differences and the cutover plan
```
