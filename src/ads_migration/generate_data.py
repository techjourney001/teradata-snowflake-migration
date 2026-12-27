"""Simulated advertising extracts, as the legacy warehouse would export them.

    python -m ads_migration.generate_data

Two deliveries, like a real cutover: the history up to November 2024, then December while both systems run in
parallel. The awkward parts are deliberate, because they behave differently in Teradata and Snowflake:
rows delivered twice (some in the second delivery), channels typed in mixed case or with trailing spaces, and
advertisers with no activity in a month.
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXTRACTS = ROOT / "data" / "extracts"
CUTOVER = date(2024, 12, 1)
WORDS = ["Northern", "Atlas", "Summit", "Riverside", "Pioneer", "Crown", "Harbour", "Apex", "Meridian", "Granite"]
TRADES = ["Travel", "Fashion", "Motors", "Foods", "Insurance", "Electronics", "Homes", "Sports"]
CHANNELS = {"display": ["Display", "DISPLAY", "display"], "search": ["Search", "search", "Search "],
            "programmatic": ["Programmatic", "PROGRAMMATIC"], "email": ["Email", "email"]}


def write(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def generate(seed: int = 42) -> dict[str, dict[str, list[list]]]:
    r = random.Random(seed)
    advertisers = [[f"ADV-{i:04d}", f"{WORDS[(i - 1) % 10]} {TRADES[(i - 1) // 10]}",
                    r.choice(["0.0500", "0.0750", "0.1000", "0.1250", "0.1500"])] for i in range(1, 81)]
    campaigns, performance = [], []
    for i in range(1, 401):
        start = date(2024, 1, 1) + timedelta(days=r.randint(0, 350))
        end = min(start + timedelta(days=r.randint(7, 60)), date(2024, 12, 31))
        campaign = [f"CMP-{i:05d}", f"ADV-{r.randint(1, 80):04d}", r.choice(CHANNELS[r.choice(list(CHANNELS))]),
                    start, end]
        if r.random() < 0.1:                                # a later snapshot moved the campaign's end date
            campaigns.append([*campaign[:4], end + timedelta(days=14), start])
            campaigns.append([*campaign, start + timedelta(days=3)])
        else:
            campaigns.append([*campaign, start])
        for n in range((end - start).days + 1):
            impressions = r.randint(1_000, 200_000)
            revenue = (Decimal(impressions) / 1000 * Decimal(r.randint(150, 1200)) / 100).quantize(Decimal("0.01"))
            performance.append([campaign[0], start + timedelta(days=n), impressions,
                                int(impressions * r.uniform(0.002, 0.04)), revenue])

    history = [p for p in performance if p[1] < CUTOVER]
    december = [p for p in performance if p[1] >= CUTOVER]
    resent_later = r.sample([p for p in history if p[1] >= date(2024, 11, 24)], 12)
    history += r.sample(history, 45)
    december += r.sample(december, 5) + resent_later
    return {
        "2024-11": {"advertisers": advertisers, "campaigns": [c for c in campaigns if c[5] < CUTOVER],
                    "ad_performance": history},
        "2024-12": {"campaigns": [c for c in campaigns if c[5] >= CUTOVER], "ad_performance": december},
    }


HEADERS = {
    "advertisers": ["advertiser_id", "advertiser_name", "fee_rate"],
    "campaigns": ["campaign_id", "advertiser_id", "channel", "start_date", "end_date", "snapshot_date"],
    "ad_performance": ["campaign_id", "event_date", "impressions", "clicks", "revenue_gbp"],
}


def main() -> None:
    for delivery, files in generate().items():
        for name, rows in files.items():
            write(EXTRACTS / delivery / f"{name}.csv", HEADERS[name], rows)
            print(f"{delivery}/{name}.csv: {len(rows):,} rows")


if __name__ == "__main__":
    main()
