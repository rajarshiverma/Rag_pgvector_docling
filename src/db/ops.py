import uuid
import psycopg2
import psycopg2.extras
from src.db.connection import get_cursor

def check_document_exists(file_name: str, checksum: str) -> bool:
    """Checks if a document with the given filename and checksum already exists."""
    with get_cursor() as cur:
        cur.execute(
            "SELECT 1 FROM documents WHERE file_name = %s AND checksum = %s",
            (file_name, checksum)
        )
        return cur.fetchone() is not None

def register_document(file_name: str, file_path: str, checksum: str) -> str:
    """Registers a new document in the database and returns its ID."""
    doc_id = str(uuid.uuid4())
    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO documents (id, file_name, file_path, checksum)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (doc_id, file_name, file_path, checksum)
        )
        result = cur.fetchone()
        return result['id']

def insert_chunks(doc_id: str, chunks: list):
    """Inserts multiple chunks into the database."""
    if not chunks:
        return
        
    with get_cursor(commit=True) as cur:
        # Prepare data for executemany
        data = [
            (
                str(uuid.uuid4()),
                doc_id,
                i,
                chunk['content'],
                # Phase 4: Use actual embedding
                # Postgres vector syntax: '[0.1,0.2,...]'
                str(chunk['embedding']), 
                psycopg2.extras.Json(chunk['metadata'])
            )
            for i, chunk in enumerate(chunks)
        ]
        
        cur.executemany(
            """
            INSERT INTO chunks (id, document_id, chunk_index, content, embedding, metadata)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            data
        )

def search_chunks(query_embedding: list, limit: int = 5) -> list:
    """
    Searches for the most similar chunks using cosine distance.
    """
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT 
                c.content, 
                c.metadata, 
                1 - (c.embedding <=> %s) AS score 
            FROM chunks c
            ORDER BY c.embedding <=> %s
            LIMIT %s
            """,
            (str(query_embedding), str(query_embedding), limit)
        )
        return cur.fetchall()

