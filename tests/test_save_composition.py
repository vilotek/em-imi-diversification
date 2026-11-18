""" """

import datetime as dt

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

import ingest_composition as ic

DAY = dt.date(2025, 10, 24)


@pytest.fixture
def engine():
    eng = create_engine("sqlite:///:memory:")
    with eng.begin() as conn:
        conn.execute(text("""
            CREATE TABLE index_composition (
                comp_id INTEGER PRIMARY KEY AUTOINCREMENT,
                instrument_id INT NOT NULL,
                snapshot_date DATE NOT NULL,
                country VARCHAR(60) NOT NULL,
                weight_pct NUMERIC NOT NULL,
                sector VARCHAR(60),
                source VARCHAR(60),
                UNIQUE (instrument_id, snapshot_date, country, sector)
            )
        """))
    return eng


def make_rows(source, country_sector_weight):
    return pd.DataFrame(
        [
            {
                "instrument_id": 1,
                "snapshot_date": DAY,
                "country": c,
                "weight_pct": w,
                "sector": s,
                "source": source,
            }
            for c, s, w in country_sector_weight
        ]
    )


def count(engine, source=None):
    q = "SELECT COUNT(*) FROM index_composition"
    params = {}
    if source:
        q += " WHERE source = :s"
        params["s"] = source
    with engine.connect() as conn:
        return conn.execute(text(q), params).scalar()


def test_running_twice_does_not_duplicate_rows(engine):
    rows = make_rows(
        "iShares (manual download)", [("Taiwan", "ALL", 27.5), ("Korea", "ALL", 20.7)]
    )
    ic.save_composition(rows, engine)
    ic.save_composition(rows, engine)
    assert count(engine) == 2


def test_second_run_replaces_old_weights(engine):
    ic.save_composition(
        make_rows("iShares (manual download)", [("Taiwan", "ALL", 20.0)]), engine
    )
    ic.save_composition(
        make_rows("iShares (manual download)", [("Taiwan", "ALL", 27.5)]), engine
    )
    with engine.connect() as conn:
        w = conn.execute(text("SELECT weight_pct FROM index_composition")).scalar()
    assert float(w) == pytest.approx(27.5)


def test_loading_ishares_does_not_delete_yfinance_sector_rows_from_same_day(engine):
    yf_rows = make_rows(
        "yfinance funds_data",
        [("ALL", "Technology", 30.0), ("ALL", "Financials", 20.0)],
    )
    ic.save_composition(yf_rows, engine)

    ic.save_composition(
        make_rows("iShares (manual download)", [("Taiwan", "ALL", 27.5)]), engine
    )

    assert count(engine, "yfinance funds_data") == 2
    assert count(engine, "iShares (manual download)") == 1
