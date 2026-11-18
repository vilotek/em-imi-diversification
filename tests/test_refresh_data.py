import datetime as dt

import pandas as pd
import pytest

import refresh_data as rd

TODAY = dt.date(2025, 6, 10)


def raw_yfinance_frame(multiindex=True):
    """Similar to yfinance frame"""
    idx = pd.DatetimeIndex(
        ["2025-06-05", "2025-06-06", "2025-06-09", "2025-06-10"], name="Date"
    )
    data = {
        "Open": [10, 11, 12, 13.0],
        "High": [11, 12, 13, 14.0],
        "Low": [9, 10, 11, 12.0],
        "Close": [10.5, 11.5, None, 13.5],
        "Adj Close": [10.5, 11.5, None, 13.5],
        "Volume": [100, 200, 0, 300],
    }
    df = pd.DataFrame(data, index=idx)
    if multiindex:
        df.columns = pd.MultiIndex.from_product([df.columns, ["EIMI.L"]])
    return df


def test_multiindex_columns_are_flattened():
    out = rd.clean_prices(raw_yfinance_frame(multiindex=True), 1, TODAY)
    assert "close_price" in out.columns


def test_columns_match_database_table():
    out = rd.clean_prices(raw_yfinance_frame(), 1, TODAY)
    assert list(out.columns) == [
        "instrument_id",
        "trade_date",
        "open_price",
        "high_price",
        "low_price",
        "close_price",
        "adj_close",
        "volume",
    ]


def test_today_is_excluded_because_session_may_be_open():
    out = rd.clean_prices(raw_yfinance_frame(), 1, TODAY)
    assert TODAY not in set(out["trade_date"])


def test_rows_without_prices_are_dropped():
    out = rd.clean_prices(raw_yfinance_frame(), 1, TODAY)
    assert dt.date(2025, 6, 9) not in set(out["trade_date"])
    assert len(out) == 2


def test_rows_not_newer_than_last_date_are_dropped():
    out = rd.clean_prices(raw_yfinance_frame(), 1, TODAY, last_date=dt.date(2025, 6, 5))
    assert out["trade_date"].tolist() == [dt.date(2025, 6, 6)]


def test_instrument_id_is_set_and_dates_are_plain_dates():
    out = rd.clean_prices(raw_yfinance_frame(), 3, TODAY)
    assert (out["instrument_id"] == 3).all()
    assert all(type(d) is dt.date for d in out["trade_date"])


def test_all_rows_filtered_gives_empty_frame_not_error():
    out = rd.clean_prices(raw_yfinance_frame(), 1, TODAY, last_date=dt.date(2025, 6, 9))
    assert out.empty
