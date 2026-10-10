"""
Module to connect to database which every file is using

"""

import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()


def get_engine():
    user = os.environ["POSTGRES_USER"]
    password = os.environ["POSTGRES_PASSWORD"]
    db = os.environ["POSTGRES_DB"]
    port = os.environ.get("DB_PORT", "5432")
    return create_engine(f"postgresql+pg8000://{user}:{password}@localhost:{port}/{db}")


def run_query(sql_path: str, engine=None) -> pd.DataFrame:
    engine = engine or get_engine()
    with open(sql_path, "r", encoding="utf-8") as f:
        query = f.read()
    with engine.connect() as connection:
        return pd.read_sql(text(query), connection)
