"""
Loads country and sector weights from a manually downloaded iShares
holdings CSV into index_composition.

Why manual download instead of scraping: the iShares site sits behind an
investor-type gate and some bot protection that a plain requests call
can't reliably get past. Downloading the file once through a real browser
sidesteps that entirely.

Usage:
    1. Download the fund's holdings CSV from ishares.com.
    2. Save it into data/raw/.
    3. python src/ingest_composition.py ../data/raw/<file>.csv
"""

import sys

import pandas as pd
from sqlalchemy import text
import re
from datetime import datetime

from db import get_engine

ENGINE = get_engine()


def load_holdings_csv(
    path: str, instrument_id: int = 1, snapshot_date=None
) -> pd.DataFrame:
    # iShares CSVs have a few metadata rows before the real header row -- find it first.
    with open(path, "r", encoding="utf-8-sig") as f:
        lines = f.readlines()
    header_idx = next(i for i, line in enumerate(lines) if "Weight" in line)

    df = pd.read_csv(
        path, skiprows=header_idx, encoding="utf-8-sig", on_bad_lines="skip"
    )
    df.columns = df.columns.str.strip()

    weight_col = next(c for c in df.columns if "Weight" in c)
    country_col = next(c for c in df.columns if "Location" in c or "Country" in c)
    sector_col = next(c for c in df.columns if "Sector" in c)

    df[weight_col] = df[weight_col].astype(str).str.replace(",", "")
    df[weight_col] = pd.to_numeric(df[weight_col], errors="coerce")
    df = df.dropna(subset=[weight_col])

    if snapshot_date is None:
        header_text = " ".join(lines[:5])
        match = re.search(
            r'as of,?\s*"?(\d{1,2})/(\w+)/(\d{4})"?', header_text, re.IGNORECASE
        )
        if match:
            day, month, year = match.groups()
            month = month[:3]  # "Sept" -> "Sep"
            snapshot_date = pd.Timestamp(
                datetime.strptime(f"{day}/{month}/{year}", "%d/%b/%Y")
            )
        else:
            snapshot_date = pd.Timestamp.today().normalize()

    # "ALL" is a sentinel so both rollups fit the same (country, sector) schema
    # without needing NULLs -- country totals get sector="ALL", and vice versa.
    countries = df.groupby(country_col)[weight_col].sum().reset_index()
    countries.columns = ["country", "weight_pct"]
    countries["sector"] = "ALL"

    sectors = df.groupby(sector_col)[weight_col].sum().reset_index()
    sectors.columns = ["sector", "weight_pct"]
    sectors["country"] = "ALL"

    comp = pd.concat([countries, sectors], ignore_index=True)
    comp["instrument_id"] = instrument_id
    comp["snapshot_date"] = snapshot_date
    comp["source"] = "iShares (manual download)"

    return comp[
        ["instrument_id", "snapshot_date", "country", "weight_pct", "sector", "source"]
    ]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python src/ingest_composition.py <path_to_csv>")
        sys.exit(1)

    comp = load_holdings_csv(sys.argv[1])
    print(comp.head(10))

    instrument_id = int(comp["instrument_id"].iloc[0])
    snapshot_date = comp["snapshot_date"].iloc[0]

    # Make this safe to re-run on the same day: replace any existing snapshot
    # for this instrument/date instead of duplicating it (and hitting uq_comp).
    with ENGINE.begin() as conn:
        conn.execute(
            text(
                "DELETE FROM index_composition WHERE instrument_id = :iid AND snapshot_date = :sdate"
            ),
            {"iid": instrument_id, "sdate": snapshot_date},
        )

    comp.to_sql("index_composition", ENGINE, if_exists="append", index=False)
    print(f"Loaded {len(comp)} rows into index_composition")
