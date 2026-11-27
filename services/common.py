import os, sqlite3
from pathlib import Path
from contextlib import contextmanager

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

@contextmanager
def connect(db_name: str):
    conn = sqlite3.connect(DATA_DIR / db_name, timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def rowdict(row):
    return dict(row) if row else None
