"""Load the raw CSV files into a local SQLite database and run SQL files against it."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src.config import DB_PATH, RAW_DIR, SQL_DIR


def load(raw_dir: Path = RAW_DIR, db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as con:
        for table in ("users", "events", "orders"):
            pd.read_csv(raw_dir / f"{table}.csv").to_sql(table, con, if_exists="replace", index=False)
        con.execute("CREATE INDEX IF NOT EXISTS idx_events_user ON events(user_id)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_events_session ON events(session_id)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id)")


def run_sql(name: str, db_path: Path = DB_PATH, sql_dir: Path = SQL_DIR) -> pd.DataFrame:
    """Run sql/<name>.sql and return the result as a DataFrame."""
    query = (sql_dir / f"{name}.sql").read_text(encoding="utf-8")
    with sqlite3.connect(db_path) as con:
        return pd.read_sql_query(query, con)
