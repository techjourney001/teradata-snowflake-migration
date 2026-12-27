"""The simulated extracts and the Teradata behaviour that the legacy results are built on."""
from collections import Counter
from decimal import Decimal

import pytest

from ads_migration import generate_data
from ads_migration import legacy_emulator as emulator
from ads_migration.generate_data import EXTRACTS, HEADERS, write


@pytest.fixture
def delivery(tmp_path):
    """One advertiser at 5%, two campaigns whose channel differs only in case and trailing space."""
    def make(performance):
        write(tmp_path / "advertisers.csv", HEADERS["advertisers"], [["A1", "One", "0.0500"], ["A2", "Two", "0.0500"]])
        write(tmp_path / "campaigns.csv", HEADERS["campaigns"],
              [["C1", "A1", "Search", "2024-01-01", "2024-01-31", "2024-01-01"],
               ["C2", "A1", "search ", "2024-01-01", "2024-01-31", "2024-01-01"]])
        write(tmp_path / "ad_performance.csv", HEADERS["ad_performance"], performance)
        return emulator.run([tmp_path])
    return make


def test_an_exact_copy_is_discarded(delivery):
    row = ["C1", "2024-01-01", 1000, 10, "5.00"]
    assert len(delivery([row, row])["ad_performance"]) == 1


def test_channels_are_grouped_without_case_or_trailing_spaces(delivery):
    daily = delivery([["C1", "2024-01-01", 1000, 10, "5.00"], ["C2", "2024-01-01", 1000, 10, "5.00"]])["channel_daily"]
    assert [row[1] for row in daily] == ["search"]
    assert daily[0][2] == 2000


@pytest.mark.parametrize("revenue, fee", [("0.10", "0.00"), ("0.30", "0.02"), ("0.50", "0.02"), ("0.70", "0.04")])
def test_an_exact_half_is_rounded_to_the_even_digit(delivery, revenue, fee):
    assert delivery([["C1", "2024-01-01", 1000, 10, revenue]])["ad_performance"][0][5] == Decimal(fee)


def test_whole_numbers_divide_to_a_whole_number(delivery):
    assert delivery([["C1", "2024-01-01", 1500, 29, "5.00"]])["channel_daily"][0][6] == 19         # 19.33


def test_an_advertiser_without_revenue_ranks_last(delivery):
    top = delivery([["C1", "2024-01-01", 1000, 10, "5.00"]])["advertiser_monthly_top10"]
    assert [(row[1], row[2], row[4]) for row in top] == [("A1", Decimal("5.00"), 1), ("A2", None, 2)]


def test_the_extracts_contain_every_awkward_case():
    data = generate_data.generate()
    history, december = data["2024-11"], data["2024-12"]
    rows = [tuple(r) for d in (history, december) for r in d["ad_performance"]]
    assert sum(n - 1 for n in Counter(rows).values()) == 62                          # delivered twice
    assert {tuple(r) for r in history["ad_performance"]} & {tuple(r) for r in december["ad_performance"]}
    keys = {r[:2] for r in rows}
    assert len(keys) == len(set(rows))                                               # never two different rows
    assert {"Search", "search", "Search "} <= {c[2] for c in history["campaigns"]}


def test_the_committed_files_are_up_to_date(tmp_path):
    for name, files in generate_data.generate().items():
        for table, rows in files.items():
            write(tmp_path / "new.csv", HEADERS[table], rows)
            assert (tmp_path / "new.csv").read_bytes() == (EXTRACTS / name / f"{table}.csv").read_bytes()
    deliveries = sorted(EXTRACTS.iterdir())
    for n, folder in enumerate(deliveries, start=1):
        for table, rows in emulator.run(deliveries[:n]).items():
            write(tmp_path / "new.csv", emulator.REPORTS[table], rows)
            assert (tmp_path / "new.csv").read_bytes() == (emulator.RESULTS / folder.name / f"{table}.csv").read_bytes()
