"""One small interface over the two engines: DuckDB for local runs and CI, Snowflake for the real target."""
from __future__ import annotations

import os
from pathlib import Path

from ads_migration.generate_data import EXTRACTS, ROOT

DUCKDB_PATH = Path(os.getenv("DUCKDB_PATH", str(ROOT / "local.duckdb")))
RAW_TABLES = {
    "advertisers": {"advertiser_id": "varchar", "advertiser_name": "varchar", "fee_rate": "decimal(5,4)"},
    "campaigns": {"campaign_id": "varchar", "advertiser_id": "varchar", "channel": "varchar", "start_date": "date",
                  "end_date": "date", "snapshot_date": "date"},
    "ad_performance": {"campaign_id": "varchar", "event_date": "date", "impressions": "bigint", "clicks": "bigint",
                       "revenue_gbp": "decimal(12,2)"},
}


class Warehouse:
    def __init__(self, target: str):
        self.target = target
        if target == "snowflake":
            import snowflake.connector
            self.connection = snowflake.connector.connect(
                account=os.environ["SNOWFLAKE_ACCOUNT"], user=os.environ["SNOWFLAKE_USER"],
                private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"],
                role="ADS_MIGRATION", warehouse="ADS_MIGRATION_WH", database="ADS_MIGRATION")
            self.cursor = self.connection.cursor()
        else:
            import duckdb
            self.connection = self.cursor = duckdb.connect(str(DUCKDB_PATH))

    def __enter__(self) -> Warehouse:
        return self

    def __exit__(self, *_) -> None:
        self.connection.close()

    def query(self, sql: str) -> list[tuple]:
        return self.cursor.execute(sql).fetchall()

    def run(self, sql: str) -> None:
        self.cursor.execute(sql)

    def load(self, delivery: str) -> dict[str, int]:
        """Load one delivery into the raw tables. Loading it again replaces it, so a retry cannot double the rows."""
        self.run("create schema if not exists raw")
        loaded = {}
        for table, columns in RAW_TABLES.items():
            spec = ", ".join(f"{name} {kind}" for name, kind in columns.items())
            self.run(f"create table if not exists raw.{table} ({spec}, delivery varchar)")
            file = EXTRACTS / delivery / f"{table}.csv"
            if not file.exists():
                continue
            self.run(f"delete from raw.{table} where delivery = '{delivery}'")
            if self.target == "snowflake":
                self._copy_from_stage(table, delivery, file)
            else:
                kinds = ", ".join(f"'{name}': '{kind}'" for name, kind in columns.items())
                self.run(f"insert into raw.{table} select *, '{delivery}' from "
                         f"read_csv('{file.as_posix()}', header = true, columns = {{{kinds}}})")
            loaded[table] = self.query(f"select count(*) from raw.{table} where delivery = '{delivery}'")[0][0]
        return loaded

    def _copy_from_stage(self, table: str, delivery: str, file: Path) -> None:
        self.run("create stage if not exists raw.extracts "
                 "file_format = (type = csv skip_header = 1 field_optionally_enclosed_by = '\"')")
        stage = f"@raw.extracts/{delivery}/{table}/"
        self.run(f"put 'file://{file.as_posix()}' {stage} overwrite = true")
        positions = ", ".join(f"${n}" for n in range(1, len(RAW_TABLES[table]) + 1))
        self.run(f"copy into raw.{table} from (select {positions}, '{delivery}' from {stage}) "
                 "force = true on_error = abort_statement")
