"""The converter, the loader and the reconciliation itself."""
from datetime import date
from decimal import Decimal

import pytest

from ads_migration import warehouse
from ads_migration.convert import CONVERTED, convert, converted_scripts
from ads_migration.reconcile import compare

LEGACY = [["2024-01-01", "search", "2000", "20", "10.00", "0.50", "10"],
          ["2024-01-01", "email", "1000", "5", "4.00", "0.20", "5"]]


def migrated(**changes):
    row = {"day": date(2024, 1, 1), "channel": "search", "impressions": 2000, "clicks": 20,
           "revenue": Decimal("10.00"), "fee": Decimal("0.50"), "rate": 10} | changes
    return [tuple(row.values()), (date(2024, 1, 1), "email", 1000, 5, Decimal("4.00"), Decimal("0.20"), 5)]


def test_identical_tables_match():
    assert compare("channel_daily", LEGACY, migrated()).matches


def test_one_penny_is_reported():
    result = compare("channel_daily", LEGACY, migrated(fee=Decimal("0.51")))
    assert not result.matches
    assert dict(result.different) == {"platform_fee_gbp": 1}
    assert result.fee_difference_gbp == Decimal("0.01")


def test_null_is_not_zero():
    assert compare("channel_daily", LEGACY, migrated(rate=None)).differing_rows == 1


def test_a_missing_row_and_an_extra_copy_are_reported():
    assert compare("channel_daily", LEGACY, migrated()[:1]).missing == 1
    assert compare("channel_daily", LEGACY, migrated() + migrated()[:1]).unexpected == 1


def test_a_split_channel_is_reported_even_when_the_totals_agree():
    half = {"impressions": 1000, "clicks": 10, "revenue": Decimal("5.00"), "fee": Decimal("0.25")}
    result = compare("channel_daily", LEGACY, migrated(**half) + migrated(channel="SEARCH", **half)[:1])
    assert result.revenue_difference_gbp == 0
    assert (result.differing_rows, result.unexpected) == (1, 1)


def test_converted_files_are_up_to_date():
    assert {p.name: p.read_text(encoding="utf-8") for p in CONVERTED.glob("*.sql")} == converted_scripts()


def test_only_one_insert_per_script():
    with pytest.raises(ValueError):
        convert(".LOGON x\nDELETE FROM ADS_DW.CAMPAIGN;")


def test_loading_a_delivery_twice_does_not_double_it(tmp_path, monkeypatch):
    monkeypatch.setattr(warehouse, "DUCKDB_PATH", tmp_path / "test.duckdb")
    with warehouse.Warehouse("duckdb") as w:
        first = w.load("2024-12")
        assert w.load("2024-12") == first
        assert w.query("select count(*) from raw.ad_performance") == [(first["ad_performance"],)]
