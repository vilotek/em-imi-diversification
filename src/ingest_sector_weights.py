"""
Loads sector weightings straight from yfinance. No scraping needed, this
data is available directly through the API. Country-level weights aren't
available this way, those come from ingest_composition.py instead.

Usage: python src/ingest_sector_weights.py
"""

import pandas as pd
import yfinance as yf
from sqlalchemy import text

from db import get_engine

ENGINE = get_engine()

TICKER = "IS3N.DE"
INSTRUMENT_ID = 1


def main() -> None:
    fund = yf.Ticker(TICKER).funds_data
    sectors = fund.sector_weightings
    if not sectors:
        print("No sector weighting data returned by yfinance.")
        return

    df = pd.DataFrame(list(sectors.items()), columns=["sector", "weight_pct"])
    df["weight_pct"] = (
        df["weight_pct"] * 100
    )  # yfinance returns fractions (0-1), not percent
    df["country"] = (
        "ALL"  # sentinel, consistent with ingest_composition.py's convention
    )
    df["instrument_id"] = INSTRUMENT_ID
    df["snapshot_date"] = pd.Timestamp.today().normalize()
    df["source"] = "yfinance funds_data"

    df = df[
        ["instrument_id", "snapshot_date", "country", "weight_pct", "sector", "source"]
    ]

    snapshot_date = df["snapshot_date"].iloc[0]

    # Make this safe to re-run on the same day: replace this instrument's
    # sector rows for today instead of duplicating them (and hitting uq_comp).
    with ENGINE.begin() as conn:
        conn.execute(
            text(
                "DELETE FROM index_composition WHERE instrument_id = :iid "
                "AND snapshot_date = :sdate AND country = 'ALL'"
            ),
            {"iid": INSTRUMENT_ID, "sdate": snapshot_date},
        )

    df.to_sql("index_composition", ENGINE, if_exists="append", index=False)
    print(f"Loaded {len(df)} sector rows")
    print(df)


if __name__ == "__main__":
    main()
