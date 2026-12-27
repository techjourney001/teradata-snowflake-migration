"""Run the whole migration and reconcile it.

    python -m ads_migration.pipeline                       # DuckDB, no account needed
    python -m ads_migration.pipeline --target snowflake    # see "Run it on Snowflake" in the README

  1. load the history, build the dbt models, reconcile with the legacy results
  2. load the December delivery (parallel run), build again incrementally, reconcile again
  3. run the straight conversion on the same data and measure how far off it is

Writes results/<target>.json. Exit code 1 if the dbt models do not match the legacy results.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

from ads_migration.convert import converted_scripts, for_engine
from ads_migration.generate_data import EXTRACTS, ROOT
from ads_migration.reconcile import Result, reconcile
from ads_migration.warehouse import DUCKDB_PATH, Warehouse


def dbt_build(target: str, full_refresh: bool) -> None:
    command = [sys.executable, "-m", "dbt.cli.main", "build", "--project-dir", "dbt", "--profiles-dir", "dbt",
               "--target", target, *(["--full-refresh"] if full_refresh else [])]
    subprocess.run(command, cwd=ROOT, check=True, env={**os.environ, "DUCKDB_PATH": str(DUCKDB_PATH)})


def show(title: str, results: list[Result]) -> dict:
    print(f"\n{title}")
    for r in results:
        print(f"  [{'MATCH' if r.matches else 'DIFFERENT'}] {r.table}: legacy {r.legacy_rows:,} rows, migrated "
              f"{r.migrated_rows:,}; missing {r.missing:,}, unexpected {r.unexpected:,}, "
              f"different {r.differing_rows:,} {dict(r.different) or ''}")
    return {r.table: r.as_dict() for r in results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--target", choices=["duckdb", "snowflake"], default="duckdb")
    target = parser.parse_args().target
    deliveries = sorted(p.name for p in EXTRACTS.iterdir() if p.is_dir())
    report, matched = {"target": target}, True
    with Warehouse(target) as w:
        w.run("drop schema if exists raw cascade")
    for n, delivery in enumerate(deliveries):
        with Warehouse(target) as w:                      # closed while dbt runs: DuckDB allows one writer
            print(f"\nLoaded {delivery}:", w.load(delivery))
        dbt_build(target, full_refresh=n == 0)
        with Warehouse(target) as w:
            results = reconcile(w, "marts", delivery)
        report[f"dbt_models_{delivery}"] = show(f"dbt models, after delivery {delivery}", results)
        matched &= all(r.matches for r in results)
    with Warehouse(target) as w:
        w.run("create schema if not exists converted")
        for sql in converted_scripts().values():
            w.run(for_engine(sql, target))
        report["straight_conversion"] = show("Straight conversion, same data", reconcile(w, "converted", delivery))
    path = ROOT / "results" / f"{target}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"\n{'The dbt models match the legacy results.' if matched else 'The dbt models do NOT match.'} {path}")
    sys.exit(0 if matched else 1)


if __name__ == "__main__":
    main()
