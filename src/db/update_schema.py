from src.db.connection import get_cursor
from src.db.init_db import SCHEMA_SQL

def update_schema():
    print("🔄 Updating schema to dimension 384 (Single Transaction)...")
    with get_cursor(commit=True) as cur:
        # Drop
        cur.execute("DROP TABLE IF EXISTS chunks CASCADE;")
        cur.execute("DROP TABLE IF EXISTS documents CASCADE;")
        print("🗑️  Dropped existing tables.")
        
        # Create
        cur.execute(SCHEMA_SQL)
        print("✅ Schema re-initialized with new dimension.")

if __name__ == "__main__":
    update_schema()
