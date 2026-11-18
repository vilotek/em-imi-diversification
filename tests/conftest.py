"""
Sets up legal safeguards BEFORE importing from `src/`.
Modules such as `db.py`, `ingest_macro.py`, etc., read these upon import.
None of the other tests connect to an external database or the internet.
"""

import os

os.environ.setdefault("POSTGRES_USER", "test")
os.environ.setdefault("POSTGRES_PASSWORD", "test")
os.environ.setdefault("POSTGRES_DB", "test")
os.environ.setdefault("FRED_API_KEY", "fake-key-for-tests")
