import yfinance as yf
import pandas as pd
from sqlalchemy import text

from db import get_engine

ENGINE = get_engine()

INSTRUMENTS = {
    "IS3N.DE": 1,
    "SXR8.DE": 2,
    "VWCE.DE": 3,
}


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

    df = yf.download(ticker, start=start, auto_adjust=False, progress=False)
    if df.empty:
        print(f"{ticker}: brak nowych danych (ostatnia w bazie: {last_date})")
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
            f"{ticker}: pominięto {dropped} niekompletnych wierszy (prawdopodobnie trwająca sesja)"
        )

    if df.empty:
        print(f"{ticker}: po odfiltrowaniu nie zostały żadne kompletne wiersze")
        return

    df.to_sql("prices_daily", ENGINE, if_exists="append", index=False)
    print(f"{ticker}: dodano {len(df)} nowych wierszy")


def refresh_materialized_views() -> None:
    pass


if __name__ == "__main__":
    for ticker, instrument_id in INSTRUMENTS.items():
        refresh_instrument(ticker, instrument_id)
    refresh_materialized_views()
