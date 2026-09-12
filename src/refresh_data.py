import yfinance as yf
import pandas as pd
from sqlalchemy import text
from utils import retry, setup_logging

from db import get_engine

ENGINE = get_engine()

INSTRUMENTS = {
    "IS3N.DE": 1,
    "SXR8.DE": 2,
    "VWCE.DE": 3,
}


@retry(times=3, delay=3.0)
def _download(ticker: str, start: str) -> pd.DataFrame:
    df = yf.download(ticker, start=start, auto_adjust=False, progress=False)
    if df is None:
        raise RuntimeError(f"yfinance returned None for {ticker}")
    return df


def refresh_instrument(ticker: str, instrument_id: int) -> None:
    with ENGINE.connect() as conn:
        last_date = conn.execute(
            text("SELECT MAX(trade_date) FROM prices_daily WHERE instrument_id = :iid"),
            {"iid": instrument_id},
        ).scalar()

    start = (
        (last_date + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        if last_date
        else "2013-01-01"
    )
    if last_date and last_date >= pd.Timestamp.today().date():
        print(f"{ticker}: already up to date (last row: {last_date})")
        return

    df = _download(ticker, start=start)
    if df.empty:
        print(f"{ticker}: no new data (latest in DB: {last_date})")
        return

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.reset_index().rename(
        columns={
            "Date": "trade_date",
            "Open": "open_price",
            "High": "high_price",
            "Low": "low_price",
            "Close": "close_price",
            "Adj Close": "adj_close",
            "Volume": "volume",
        }
    )
    df["instrument_id"] = instrument_id
    df = df[
        [
            "instrument_id",
            "trade_date",
            "open_price",
            "high_price",
            "low_price",
            "close_price",
            "adj_close",
            "volume",
        ]
    ]

    before = len(df)
    df = df.dropna(subset=["close_price", "adj_close"])
    dropped = before - len(df)
    if dropped:
        print(
            print(
                f"{ticker}: skipped {dropped} incomplete rows (likely an open session)"
            )
        )

    if df.empty:
        print(f"{ticker}: no complete rows left after filtering")
        return

    df.to_sql("prices_daily", ENGINE, if_exists="append", index=False)
    print(f"{ticker}: added {len(df)} new rows")


def refresh_materialized_views() -> None:
    pass


if __name__ == "__main__":
    for ticker, instrument_id in INSTRUMENTS.items():
        refresh_instrument(ticker, instrument_id)
    refresh_materialized_views()
