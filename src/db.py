"""
Wspólny moduł do łączenia z bazą i wczytywania zapytań SQL z plików.
Importowany przez wszystkie notatniki -- jedno źródło prawdy,
żeby connection string nie był powielony w czterech miejscach.
"""

import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()


def get_engine():
    user = os.environ["POSTGRES_USER"]
    password = os.environ["POSTGRES_PASSWORD"]
    db = os.environ["POSTGRES_DB"]
    port = os.environ.get("DB_PORT", "5432")
    return create_engine(f"postgresql+pg8000://{user}:{password}@localhost:{port}/{db}")


def run_query(sql_path: str, engine=None) -> pd.DataFrame:
    """Wczytuje zapytanie z pliku .sql i zwraca wynik jako DataFrame."""
    engine = engine or get_engine()
    with open(sql_path, "r", encoding="utf-8") as f:
        query = f.read()
    return pd.read_sql(query, engine)
