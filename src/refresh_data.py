import yfinance as yf
import pandas as pd
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from utils import retry, setup_logging

from db import get_engine

ENGINE = get_engine()

INSTRUMENTS = {
    "EIMI.L": 1,
    "CSPX.L": 2,
    "VWRA.L": 3,
}


@retry(times=3, delay=3.0)
def _download(ticker: str, start: str) -> pd.DataFrame:
    df = yf.download(ticker, start=start, auto_adjust=False, progress=False)
    if df is None:
        raise RuntimeError(f"yfinance returned None for {ticker}")
    return df


def _insert_ignore_duplicates(table, conn, keys, data_iter):
    """to_sql `method=` callable: ON CONFLICT DO NOTHING on (instrument_id, trade_date)."""
    data = [dict(zip(keys, row)) for row in data_iter]
    stmt = insert(table.table).values(data)
    stmt = stmt.on_conflict_do_nothing(index_elements=["instrument_id", "trade_date"])
    conn.execute(stmt)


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

    df.to_sql(
        "prices_daily",
        ENGINE,
        if_exists="append",
        index=False,
        method=_insert_ignore_duplicates,
    )
    print(f"{ticker}: added {len(df)} new rows")


def refresh_materialized_views() -> None:
    pass


if __name__ == "__main__":
    for ticker, instrument_id in INSTRUMENTS.items():
        refresh_instrument(ticker, instrument_id)
    refresh_materialized_views()
