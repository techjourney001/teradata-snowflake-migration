"""Compare migrated tables with the legacy results: every row and every column, to the penny."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from ads_migration.legacy_emulator import REPORTS, RESULTS, case_blind, read
from ads_migration.warehouse import Warehouse

KEYS = {"ad_performance": 2, "channel_daily": 2, "advertiser_monthly_top10": 2}    # the first n columns


@dataclass
class Result:
    table: str
    legacy_rows: int = 0
    migrated_rows: int = 0
    missing: int = 0                    # in the legacy results only
    unexpected: int = 0                 # in the migrated table only, including extra copies of a row
    different: Counter = field(default_factory=Counter)       # matching key, different value, per column
    differing_rows: int = 0
    revenue_difference_gbp: Decimal = Decimal(0)
    fee_difference_gbp: Decimal = Decimal(0)

    @property
    def matches(self) -> bool:
        return not (self.missing or self.unexpected or self.differing_rows)

    def as_dict(self) -> dict:
        return {**self.__dict__, "different": dict(self.different), "matches": self.matches,
                "revenue_difference_gbp": str(self.revenue_difference_gbp),
                "fee_difference_gbp": str(self.fee_difference_gbp)}


def normalise(value) -> str | Decimal | None:
    """The same form for a CSV string and a database value."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    try:
        return Decimal(str(value))
    except ArithmeticError:
        return case_blind(value)


def compare(table: str, legacy: list[list], migrated: list[tuple]) -> Result:
    columns, n = REPORTS[table], KEYS[table]
    result = Result(table, len(legacy), len(migrated))
    expected = {tuple(map(normalise, row[:n])): [normalise(v) for v in row[n:]] for row in legacy}
    if len(expected) != len(legacy):
        raise ValueError(f"{table}: duplicate keys in the legacy results")
    seen = set()
    for row in migrated:
        key, values = tuple(map(normalise, row[:n])), [normalise(v) for v in row[n:]]
        if key not in expected or key in seen:
            result.unexpected += 1
            continue
        seen.add(key)
        wrong = [c for c, old, new in zip(columns[n:], expected[key], values, strict=True) if old != new]
        result.different.update(wrong)
        result.differing_rows += bool(wrong)
    result.missing = len(expected.keys() - seen)
    for name in ("revenue", "fee"):
        i = columns.index("revenue_gbp" if name == "revenue" else "platform_fee_gbp")
        totals = [sum((normalise(r[i]) or Decimal(0) for r in rows), Decimal(0)) for rows in (migrated, legacy)]
        setattr(result, f"{name}_difference_gbp", totals[0] - totals[1])
    return result


def reconcile(warehouse: Warehouse, schema: str, delivery: str) -> list[Result]:
    results = []
    for table, columns in REPORTS.items():
        legacy = [[row[c] for c in columns] for row in read(RESULTS / delivery / f"{table}.csv")]
        migrated = warehouse.query(f"select {', '.join(columns)} from {schema}.{table}")
        results.append(compare(table, legacy, migrated))
    return results
