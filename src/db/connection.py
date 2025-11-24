# src/db/connection.py
import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager

from src.config import PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASSWORD

def get_connection():
    return psycopg2.connect(
        host=PG_HOST,
        port=PG_PORT,
        dbname=PG_DB,
        user=PG_USER,
        password=PG_PASSWORD,
    )

@contextmanager
def get_cursor(commit: bool = False):
    conn = get_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()