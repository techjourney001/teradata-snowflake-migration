# Where the same SQL gives a different answer

An automatic conversion fixes the syntax. These five differences are about behaviour: the converted statement runs without an error and returns other numbers. Each effect below was measured by leaving out only that one fix and reconciling again (both deliveries). The measurements were made on DuckDB, which behaves like the Snowflake column in these cases; for number 5, `NULLS FIRST` was set explicitly.

| # | Teradata (Teradata session mode, default settings) | Snowflake | Effect if missed | Fix |
|---|---|---|---|---|
| 1 | A `SET` table silently discards an exact copy of a row | No `SET` tables; the copy is kept | 62 extra rows, revenue £39,806.03 too high, 58 channel days and the monthly top 10 wrong | Remove exact copies in `stg_ad_performance`; merge on campaign and day |
| 2 | Character columns are `NOT CASESPECIFIC`, and trailing spaces are ignored | Comparison is exact | Total revenue is still **correct**, but the channel report has 3,450 rows instead of 1,456 | `case_blind` macro in `stg_campaigns` |
| 3 | `CAST` to `DECIMAL` rounds an exact half to the even digit | Rounds an exact half away from zero | 439 fees are 1p too high (£4.39 in total) | `cast_half_even` macro: `ROUND(…, 2, 'HALF_TO_EVEN')` |
| 4 | `BIGINT / BIGINT` is truncated to a whole number | Returns decimals | All 1,456 values of clicks per 1,000 impressions differ | `whole_division` macro |
| 5 | `NULL` sorts lowest, so it is last in `DESC` order | `NULL` sorts highest, so it is first | Advertisers with no revenue take rank 1 and every real top-10 row disappears | `NULLS LAST` |

sqlglot, the converter used here, handles number 5 by itself. It does not warn about the other four.

Two details that are easy to get wrong:

- **Rounding depends on the function.** In Teradata, `CAST` follows the system setting `RoundHalfwayMagUp` (default: half to even), but `ROUND()` always rounds a half away from zero. So `HALF_TO_EVEN` is right for a migrated `CAST` and wrong for a migrated `ROUND()`. On a real system, check the setting first.
- **Case sensitivity depends on the session mode.** Tables created in ANSI mode are `CASESPECIFIC` by default. The table definitions have to be checked, not assumed.

## What was dropped, and why

| Teradata | Snowflake |
|---|---|
| `PRIMARY INDEX`, `PARTITION BY RANGE_N` | Not needed: Snowflake divides tables into micro-partitions itself. At this size a clustering key would add cost without a benefit |
| `COLLECT STATISTICS` | Maintained automatically |
| `FALLBACK` | Storage is replicated by the platform |
| BTEQ `.LOGON`, `.IF ERRORCODE` | dbt runs the models in order and stops on an error or a failed test |
| `SEL`, `NULLIFZERO`, `DATE` arithmetic | Standard SQL in the dbt models |

## Sources

- Teradata: [RoundHalfwayMagUp](https://docs.teradata.com/r/Enterprise_IntelliFlex_VMware/Database-Utilities/DBS-Control-dbscontrol/DBS-Control-Fields/RoundHalfwayMagUp), [CASESPECIFIC](https://docs.teradata.com/r/Teradata-VantageCloud-Lake/Database-Reference/Data-Types-and-Literals/Character-and-CLOB-Data-Types/CASESPECIFIC-Phrase/CASESPECIFIC-Phrase-Usage-Notes), [NULL sorts as the lowest value](https://docs.teradata.com/r/Lake-Database-Reference/Database-Design/Designing-for-Missing-Information/Null-Sorts-as-the-Lowest-Value-in-a-Collation)
- Snowflake: [ROUND](https://docs.snowflake.com/en/sql-reference/functions/round), [ORDER BY](https://docs.snowflake.com/en/sql-reference/constructs/order-by), [Teradata functional differences](https://docs.snowflake.com/migrations/snowconvert-docs/general/technical-documentation/issues-and-troubleshooting/functional-difference/teradataFDM)
