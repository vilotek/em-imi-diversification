import yfinance as yf
import pandas as pd
import logging
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from utils import retry, setup_logging

from db import get_engine

ENGINE = get_engine()
logger = logging.getLogger(__name__)

INSTRUMENTS = {
    "EIMI.L": 1,
    "CSPX.L": 2,
    "VWRA.L": 3,
}


@retry(times=3, delay=3.0)
def _download(ticker: str, start: str) -> pd.DataFrame:
    df = yf.download(ticker, start=start, auto_adjust=False, progress=False)
    if df is None or df.empty:
        raise RuntimeError(f"yfinance returned no data for {ticker}")
    return df


def _upsert_on_conflict(table, conn, keys, data_iter):
    data = [dict(zip(keys, row)) for row in data_iter]
    if not data:
        return
    stmt = insert(table.table).values(data)
    update_dict = {c.name: c for c in stmt.excluded if not c.primary_key}
    stmt = stmt.on_conflict_do_update(
        index_elements=["instrument_id", "trade_date"], set_=update_dict
    )
    conn.execute(stmt)


def clean_prices(
    df: pd.DataFrame, instrument_id: int, today, last_date=None
) -> pd.DataFrame:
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

    df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.tz_localize(None).dt.date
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

    df = df[df["trade_date"] < today]

    if last_date:
        df = df[df["trade_date"] > last_date]

    before = len(df)
    df = df.dropna(subset=["close_price", "adj_close"])
    dropped = before - len(df)
    if dropped:
        logger.warning(f"skipped {dropped} incomplete rows (likely an open session)")
    return df


def refresh_instrument(ticker: str, instrument_id: int) -> None:
    with ENGINE.connect() as conn:
        last_date = conn.execute(
            text("SELECT MAX(trade_date) FROM prices_daily WHERE instrument_id = :iid"),
            {"iid": instrument_id},
        ).scalar()

    today = pd.Timestamp.now(tz="UTC").normalize().tz_localize(None).date()

    start = (
        (last_date + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        if last_date
        else "2013-01-01"
    )

    if last_date and last_date >= today:
        logger.info(f"{ticker}: already up to date (last row: {last_date})")
        return

    try:
        df = _download(ticker, start=start)
    except Exception as e:
        logger.error(f"{ticker}: failed to download after retries. {e}")
        return

    df = clean_prices(df, instrument_id, today, last_date)

    if df.empty:
        logger.info(f"{ticker}: no complete rows left after filtering")
        return

    df.to_sql(
        "prices_daily",
        ENGINE,
        if_exists="append",
        index=False,
        method=_upsert_on_conflict,
    )
    logger.info(f"{ticker}: added/updated {len(df)} rows")


if __name__ == "__main__":
    setup_logging()
    for ticker, instrument_id in INSTRUMENTS.items():
        refresh_instrument(ticker, instrument_id)
