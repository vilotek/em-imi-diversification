"""
Downloads macro indicator time series from the FRED API and loads them
into macro_indicators. Incremental: only fetches data newer than what's
already in the database.

Requires a free FRED API key. Register at:
https://fred.stlouisfed.org/docs/api/api_key.html
Add it to .env as FRED_API_KEY=your_key_here

Usage: python src/ingest_macro.py
"""

import os

import pandas as pd
import requests
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert

from db import get_engine
from utils import retry, setup_logging

load_dotenv()
FRED_API_KEY = os.environ["FRED_API_KEY"]
ENGINE = get_engine()

# FRED series id -> what it is
SERIES = {
    "FEDFUNDS": "Effective federal funds rate (monthly)",
    "DGS10": "10-year US Treasury yield (daily)",
    "CPIAUCSL": "US CPI, all urban consumers (monthly)",
    "VIXCLS": "CBOE Volatility Index (daily)",
    "DTWEXBGS": "Trade-weighted US dollar index, broad (daily) -- DXY substitute",
}


def _insert_ignore_duplicates(table, conn, keys, data_iter):
    """to_sql `method=` callable: ON CONFLICT DO NOTHING on (indicator_code, obs_date)."""
    data = [dict(zip(keys, row)) for row in data_iter]
    stmt = insert(table.table).values(data)
    stmt = stmt.on_conflict_do_nothing(index_elements=["indicator_code", "obs_date"])
    conn.execute(stmt)


@retry(times=3, delay=3.0, exceptions=(requests.RequestException,))
def fetch_series(series_id: str, start: str) -> pd.DataFrame:
    url = "https://api.stlouisfed.org/fred/series/observations"
    params = {
        "series_id": series_id,
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "observation_start": start,
    }
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()

    observations = resp.json()["observations"]
    if not observations:
        return pd.DataFrame(columns=["indicator_code", "obs_date", "value"])

    df = pd.DataFrame(observations)[["date", "value"]]
    df["value"] = pd.to_numeric(df["value"], errors="coerce")  # FRED marks gaps as "."
    df = df.dropna(subset=["value"])
    df = df.rename(columns={"date": "obs_date"})
    df["obs_date"] = pd.to_datetime(
        df["obs_date"]
    )  # FRED returns dates as plain strings
    df["indicator_code"] = series_id
    return df[["indicator_code", "obs_date", "value"]]


def refresh_indicator(series_id: str) -> None:
    with ENGINE.connect() as conn:
        last_date = conn.execute(
            text(
                "SELECT MAX(obs_date) FROM macro_indicators WHERE indicator_code = :code"
            ),
            {"code": series_id},
        ).scalar()

    start = (
        (last_date + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        if last_date
        else "2013-01-01"
    )

    df = fetch_series(series_id, start=start)
    if df.empty:
        print(f"{series_id}: no new data (latest in DB: {last_date})")
        return

    df.to_sql(
        "macro_indicators",
        ENGINE,
        if_exists="append",
        index=False,
        method=_insert_ignore_duplicates,
    )
    print(f"{series_id}: added {len(df)} rows")


if __name__ == "__main__":
    setup_logging()
    for series_id, description in SERIES.items():
        print(f"--- {series_id}: {description} ---")
        refresh_indicator(series_id)
