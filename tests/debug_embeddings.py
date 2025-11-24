import os
import shutil
import sys
from unittest.mock import MagicMock

# Add src to path
sys.path.append(os.getcwd())

from src.ingestion import orchestrator
from src.db.connection import get_cursor
from src.config import EMBEDDING_DIMENSION

TEST_DIR = "debug_data_phase4"
TEST_FILE = "debug_doc_phase4.pdf"

def setup():
    if os.path.exists(TEST_DIR):
        shutil.rmtree(TEST_DIR)
    os.makedirs(TEST_DIR)
    with open(os.path.join(TEST_DIR, TEST_FILE), "wb") as f:
        f.write(b"dummy content")
    
    with get_cursor(commit=True) as cur:
        cur.execute("DELETE FROM documents WHERE file_name = %s", (TEST_FILE,))

def cleanup():
    if os.path.exists(TEST_DIR):
        shutil.rmtree(TEST_DIR)

def mock_load_document(file_path):
    print(f"DEBUG: Mock load_document called for {file_path}")
    mock_doc = MagicMock()
    mock_doc.name = file_path
    mock_doc.export_to_markdown.return_value = "# Section 1\nContent 1.\n\n# Section 2\nContent 2."
    return mock_doc

def run_debug():
    print("--- Starting Manual Embedding Debug ---")
    setup()
    
    # Manual patch
    original_loader = orchestrator.load_document
    orchestrator.load_document = mock_load_document
    
    try:
        orchestrator.ingest_directory(TEST_DIR)
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Restore
        orchestrator.load_document = original_loader
    
    # Check DB
    with get_cursor() as cur:
        cur.execute("SELECT id FROM documents WHERE file_name = %s", (TEST_FILE,))
        doc = cur.fetchone()
        if doc:
            doc_id = doc['id']
            cur.execute("SELECT embedding FROM chunks WHERE document_id = %s", (doc_id,))
            rows = cur.fetchall()
            print(f"Chunks found: {len(rows)}")
            if rows:
                vec = rows[0]['embedding']
                print(f"Vector type: {type(vec)}")
                if isinstance(vec, str):
                    import json
                    vec = json.loads(vec)
                print(f"Vector dimension: {len(vec)}")
                if len(vec) == EMBEDDING_DIMENSION:
                    print("✅ Dimension matches!")
                else:
                    print(f"❌ Dimension mismatch! Expected {EMBEDDING_DIMENSION}")
        else:
            print("❌ Document not found in DB")

    cleanup()
    print("--- Manual Embedding Debug Finished ---")

if __name__ == "__main__":
    run_debug()
