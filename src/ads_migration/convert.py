"""Convert the legacy jobs to Snowflake SQL automatically, with sqlglot.

    python -m ads_migration.convert           # writes migration/converted/*.sql

This is the "straight conversion" of the project: the syntax is right and every statement runs, but nothing is
changed for the places where the same SQL gives another answer. pipeline.py runs it next to the dbt models to
measure how far off it is.
"""
from __future__ import annotations

import re
from pathlib import Path

import sqlglot
from sqlglot import exp

from ads_migration.generate_data import ROOT

LEGACY, CONVERTED = ROOT / "legacy" / "teradata", ROOT / "migration" / "converted"
RAW_NAMES = {"campaign_snapshot": "campaigns", "ad_performance_delivery": "ad_performance",
             "advertiser": "advertisers"}


def convert(script: str) -> str:
    """One BTEQ script with one INSERT ... SELECT becomes one CREATE TABLE ... AS SELECT."""
    sql = re.sub(r"^\..*$", "", script, flags=re.M)                     # BTEQ commands
    sql = re.sub(r"COLLECT STATISTICS[^;]*;", "", sql, flags=re.I)      # Snowflake keeps its own statistics
    statements = [s for s in sqlglot.parse(sql, read="teradata") if s]
    if len(statements) != 1 or not isinstance(statements[0], exp.Insert):
        raise ValueError("expected exactly one INSERT ... SELECT")
    for table in statements[0].find_all(exp.Table):
        name = table.name.lower()
        raw = name in RAW_NAMES
        table.set("this", exp.to_identifier(RAW_NAMES.get(name, name)))
        table.set("db", exp.to_identifier("raw" if raw else "converted"))
    target = statements[0].this.sql(dialect="snowflake")
    select = statements[0].expression.sql(dialect="snowflake", pretty=True)
    return f"CREATE OR REPLACE TABLE {target} AS\n{select};\n"


def converted_scripts() -> dict[str, str]:
    return {f"{p.stem}.sql": convert(p.read_text(encoding="utf-8")) for p in sorted(LEGACY.glob("*.bteq"))}


def for_engine(sql: str, target: str) -> str:
    """DuckDB only runs the converted SQL locally; it can subtract an INTEGER from a date, but not a BIGINT."""
    if target == "snowflake":
        return sql
    tree = sqlglot.parse_one(sql, read="snowflake")
    for part in list(tree.find_all(exp.Extract)):
        part.replace(exp.cast(part.copy(), "int"))
    return tree.sql(dialect="duckdb")


def main(folder: Path = CONVERTED) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, sql in converted_scripts().items():
        (folder / name).write_text(sql, encoding="utf-8", newline="\n")
        print("wrote", folder / name)


if __name__ == "__main__":
    main()
