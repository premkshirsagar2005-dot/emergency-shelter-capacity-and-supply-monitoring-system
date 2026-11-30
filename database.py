"""SQLite persistence for cleaned datasets and calculated tables."""
import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path(__file__).parent / "database" / "shelter_monitoring.db"

def save_tables(tables):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        for name, df in tables.items():
            safe = df.copy()
            for col in safe.columns:
                if pd.api.types.is_datetime64_any_dtype(safe[col]):
                    safe[col] = safe[col].astype("string")
            safe.to_sql(name, conn, if_exists="replace", index=False)

def read_table(table_name):
    allowed = {"shelters", "occupancy", "deliveries", "distributions", "requests",
               "occupancy_summary", "inventory"}
    if table_name not in allowed:
        raise ValueError("Unknown table")
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(f'SELECT * FROM "{table_name}"', conn)

def database_exists():
    return DB_PATH.exists()
