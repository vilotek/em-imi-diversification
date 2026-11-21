"""
Downloads macro indicator time series from the FRED API and loads them
into macro_indicators. Incremental: only fetches data newer than what's
already in the database.

Requires a free FRED API key. Register at:
https://fred.stlouisfed.org/docs/api/api_key.html

Usage: python src/ingest_macro.py
"""

import os
import sys
import logging

import pandas as pd
import requests
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert

from db import get_engine
from utils import retry, setup_logging

load_dotenv()

FRED_API_KEY = os.environ.get("FRED_API_KEY")
if not FRED_API_KEY:
    print("ERROR: FRED_API_KEY is missing from environment variables or .env file.")
    sys.exit(1)

ENGINE = get_engine()
logger = logging.getLogger(__name__)

# FRED series id -> what it is
SERIES = {
    "DGS10": "10-year US Treasury yield (daily)",
    "VIXCLS": "CBOE Volatility Index (daily)",
    "DTWEXBGS": "Trade-weighted US dollar index, broad (daily)",
}


def _upsert_on_conflict(table, conn, keys, data_iter):
    """to_sql method=callable: ON CONFLICT DO UPDATE on (indicator_code, obs_date)."""
    data = [dict(zip(keys, row)) for row in data_iter]
    if not data:
        return
    stmt = insert(table.table).values(data)
    update_dict = {c.name: c for c in stmt.excluded if not c.primary_key}
    stmt = stmt.on_conflict_do_update(
        index_elements=["indicator_code", "obs_date"], set_=update_dict
    )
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

    try:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as e:
        # Raise a new error without the URL to avoid logging the API key
        raise requests.RequestException(
            f"FRED {series_id}: {type(e).__name__}"
        ) from None

    observations = resp.json().get("observations", [])
    if not observations:
        return pd.DataFrame(columns=["indicator_code", "obs_date", "value"])

    df = pd.DataFrame(observations)[["date", "value"]]
    df["value"] = pd.to_numeric(df["value"], errors="coerce")  # FRED marks gaps as "."
    df = df.dropna(subset=["value"])
    df = df.rename(columns={"date": "obs_date"})
    df["obs_date"] = pd.to_datetime(df["obs_date"]).dt.date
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
        logger.info(f"{series_id}: no new data (latest in DB: {last_date})")
        return

    df.to_sql(
        "macro_indicators",
        ENGINE,
        if_exists="append",
        index=False,
        method=_upsert_on_conflict,
    )
    logger.info(f"{series_id}: added/updated {len(df)} rows")


if __name__ == "__main__":
    setup_logging()
    for series_id, description in SERIES.items():
        logger.info(f"--- {series_id}: {description} ---")
        refresh_indicator(series_id)
