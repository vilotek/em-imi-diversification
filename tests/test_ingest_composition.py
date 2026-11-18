import pandas as pd
import pytest

import ingest_composition as ic

CSV_WITH_DATE = """iShares Core MSCI EM IMI UCITS ETF
Fund Holdings as of,"24/Oct/2025"
Inception Date,"30/May/2014"

Ticker,Name,Sector,Asset Class,Weight (%),Location
TSM,TAIWAN SEMICONDUCTOR,Information Technology,Equity,10.0,Taiwan
2330,OTHER TAIWAN CO,Financials,Equity,5.0,Taiwan
005930,SAMSUNG,Information Technology,Equity,8.0,South Korea
700,TENCENT,Communication,Equity,7.0,China
XYZ,BROKEN ROW,Financials,Equity,-,China
"The content contained herein is owned by someone."
"""

CSV_NO_DATE = CSV_WITH_DATE.replace(
    'Fund Holdings as of,"24/Oct/2025"', "Fund Holdings"
)


@pytest.fixture
def csv_with_date(tmp_path):
    p = tmp_path / "holdings.csv"
    p.write_text(CSV_WITH_DATE, encoding="utf-8")
    return str(p)


@pytest.fixture
def csv_no_date(tmp_path):
    p = tmp_path / "holdings_nodate.csv"
    p.write_text(CSV_NO_DATE, encoding="utf-8")
    return str(p)


def test_output_has_expected_columns(csv_with_date):
    comp = ic.load_holdings_csv(csv_with_date)
    assert list(comp.columns) == [
        "instrument_id",
        "snapshot_date",
        "country",
        "weight_pct",
        "sector",
        "source",
    ]


def test_country_weights_are_summed_per_country(csv_with_date):
    comp = ic.load_holdings_csv(csv_with_date).set_index("country")["weight_pct"]
    assert comp["Taiwan"] == pytest.approx(15.0)
    assert comp["South Korea"] == pytest.approx(8.0)
    assert comp["China"] == pytest.approx(7.0)


def test_only_country_rows_are_returned_with_sector_all(csv_with_date):
    comp = ic.load_holdings_csv(csv_with_date)
    assert (comp["sector"] == "ALL").all()
    assert len(comp) == 3


def test_snapshot_date_is_read_from_file_header(csv_with_date):
    comp = ic.load_holdings_csv(csv_with_date)
    assert comp["snapshot_date"].iloc[0] == pd.Timestamp("2025-10-24")


def test_snapshot_date_falls_back_to_today_without_header(csv_no_date):
    comp = ic.load_holdings_csv(csv_no_date)
    assert comp["snapshot_date"].iloc[0] == pd.Timestamp.today().normalize()


def test_explicit_snapshot_date_wins(csv_with_date):
    comp = ic.load_holdings_csv(csv_with_date, snapshot_date=pd.Timestamp("2020-01-01"))
    assert comp["snapshot_date"].iloc[0] == pd.Timestamp("2020-01-01")


def test_source_and_instrument_id(csv_with_date):
    comp = ic.load_holdings_csv(csv_with_date, instrument_id=1)
    assert (comp["instrument_id"] == 1).all()
    assert (comp["source"] == "iShares (manual download)").all()
