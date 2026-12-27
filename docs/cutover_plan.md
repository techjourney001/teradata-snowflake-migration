# Cutover Plan

How this migration would move a team from Teradata to Snowflake without a day of wrong reports. Phases 1 to 4 are implemented here on simulated data. Phases 5 and 6 are the plan for a real system.

| Phase | Work | Finished when |
|---|---|---|
| 1. Inventory | List tables, jobs, users and run times. Check the session mode and the rounding setting. Remove what nobody uses | Every job has an owner and a decision: migrate, rewrite or retire |
| 2. Convert | Convert the SQL automatically, then review it against [the known differences](differences.md) | The dbt models build and their tests pass |
| 3. History load | Load the full history and reconcile every table | 0 differences |
| 4. Parallel run | Both systems process the same new deliveries. Reconcile after each one | 0 differences for one full month-end |
| 5. Cutover | Freeze changes, run a last reconciliation, point the reports to Snowflake, make Teradata read-only | Report owners confirm their figures |
| 6. Retire | Keep Teradata read-only for one more month-end, archive it, then switch it off | No queries for 30 days |

## Go or no-go

Cut over only if all of these are true:

- Every table reconciles: same rows, same keys, every value equal. A difference is explained and signed off by the report's owner, or it stops the cutover.
- The daily run finishes before the time the reports are needed.
- Access has been tested with the real roles.
- The way back has been rehearsed.

## The way back

Until phase 6, Teradata keeps receiving the same deliveries, so going back means pointing the reports to Teradata again. No data has to be copied back. Use it if a published figure is wrong and the cause is not found within the agreed time.

## Risks

| Risk | Control |
|---|---|
| Figures change without an error | Row-by-row reconciliation, not only totals |
| A delivery arrives twice | Loading replaces a delivery, and the merge keeps one row per campaign and day |
| Snowflake costs grow | X-Small warehouse, suspended after 60 seconds, with a hard credit limit |
| Two different rows for the same campaign and day | A dbt test stops the build instead of choosing one |
