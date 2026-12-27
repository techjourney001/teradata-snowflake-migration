"""The legacy results to reconcile against.

    python -m ads_migration.legacy_emulator

There is no Teradata system behind this project. This module applies the documented Teradata behaviour that the
legacy jobs in legacy/teradata rely on, in plain Python, and writes what those jobs would have produced:

  SET table          an exact copy of an existing row is discarded
  NOT CASESPECIFIC   'Display' = 'DISPLAY', and trailing spaces are ignored
  CAST to DECIMAL    an exact half is rounded to the even digit (RoundHalfwayMagUp = FALSE, the default)
  BIGINT / BIGINT    truncated to a whole number
  ORDER BY ... DESC  NULL sorts lowest, so it comes last

It shares no code with the migrated models, so an error in one does not hide in the other.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path

from ads_migration.generate_data import EXTRACTS, ROOT, write

RESULTS = ROOT / "data" / "legacy_results"
REPORTS = {
    "ad_performance": ["campaign_id", "event_date", "impressions", "clicks", "revenue_gbp", "platform_fee_gbp"],
    "channel_daily": ["event_date", "channel", "impressions", "clicks", "revenue_gbp", "platform_fee_gbp",
                      "clicks_per_mille"],
    "advertiser_monthly_top10": ["month_start", "advertiser_id", "revenue_gbp", "platform_fee_gbp", "revenue_rank"],
}


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def case_blind(value: str) -> str:
    return value.rstrip(" ").lower()


def run(deliveries: list[Path]) -> dict[str, list[list]]:
    def rows(name: str) -> list[dict]:
        return [row for d in deliveries if (d / f"{name}.csv").exists() for row in read(d / f"{name}.csv")]

    fee_rate = {a["advertiser_id"]: Decimal(a["fee_rate"]) for a in rows("advertisers")}
    campaign: dict[str, dict] = {}
    for c in rows("campaigns"):
        if c["campaign_id"] not in campaign or c["snapshot_date"] > campaign[c["campaign_id"]]["snapshot_date"]:
            campaign[c["campaign_id"]] = c

    fact = set()                                                      # a SET table
    for d in rows("ad_performance"):
        revenue = Decimal(d["revenue_gbp"])
        fee = revenue * fee_rate[campaign[d["campaign_id"]]["advertiser_id"]]
        fact.add((d["campaign_id"], d["event_date"], int(d["impressions"]), int(d["clicks"]), revenue,
                  fee.quantize(Decimal("0.01"), ROUND_HALF_EVEN)))

    daily = defaultdict(lambda: [0, 0, Decimal(0), Decimal(0)])
    monthly = defaultdict(lambda: [Decimal(0), Decimal(0)])
    for campaign_id, day, impressions, clicks, revenue, fee in fact:
        for i, value in enumerate((impressions, clicks, revenue, fee)):
            daily[day, case_blind(campaign[campaign_id]["channel"])][i] += value
        for i, value in enumerate((revenue, fee)):
            monthly[day[:8] + "01", campaign[campaign_id]["advertiser_id"]][i] += value

    top10 = []
    for month in sorted({m for m, _ in monthly}):
        active = {a: v for (m, a), v in monthly.items() if m == month}
        for advertiser in fee_rate:                                   # NULL revenue ranks after every real value
            revenue, fee = active.get(advertiser, (None, None))
            better = sum(1 for v, _ in active.values() if revenue is None or v > revenue)
            if better < 10:
                top10.append([month, advertiser, revenue, fee, better + 1])
    return {"ad_performance": sorted(map(list, fact), key=lambda f: f[:2]),
            "channel_daily": [[*key, *v, v[1] * 1000 // v[0] if v[0] else None] for key, v in sorted(daily.items())],
            "advertiser_monthly_top10": sorted(top10, key=lambda t: (t[0], t[4], t[1]))}


def main() -> None:
    deliveries = sorted(p for p in EXTRACTS.iterdir() if p.is_dir())
    for n in range(1, len(deliveries) + 1):
        for name, rows in run(deliveries[:n]).items():
            write(RESULTS / deliveries[n - 1].name / f"{name}.csv", REPORTS[name], rows)
            print(f"{deliveries[n - 1].name}/{name}.csv: {len(rows):,} rows")


if __name__ == "__main__":
    main()
