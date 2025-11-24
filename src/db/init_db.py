# src/db/init_db.py
from src.db.connection import get_cursor
from src.config import EMBEDDING_DIMENSION

SCHEMA_SQL = f"""
CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY,
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    checksum TEXT NOT NULL,
    ingested_at TIMESTAMP DEFAULT NOW(),
    UNIQUE (file_name, checksum)
);

CREATE TABLE IF NOT EXISTS chunks (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INT NOT NULL,
    content TEXT NOT NULL,
    embedding vector({EMBEDDING_DIMENSION}) NOT NULL,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chunks_document_id
    ON chunks (document_id);

-- You can recreate the vector index after ingestion for better performance
"""

def initialize_schema():
    with get_cursor(commit=True) as cur:
        cur.execute(SCHEMA_SQL)
        print("✅ Database schema ensured.")

if __name__ == "__main__":
    initialize_schema()