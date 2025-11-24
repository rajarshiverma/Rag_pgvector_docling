import os
import shutil
import sys
from unittest.mock import MagicMock

# Add src to path just in case
sys.path.append(os.getcwd())

from src.ingestion import orchestrator
from src.db.connection import get_cursor

TEST_DIR = "debug_data_phase3"
TEST_FILE = "debug_doc.pdf"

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
    mock_doc.export_to_markdown.return_value = "Chunk 1 content.\n\nChunk 2 content."
    return mock_doc

def run_debug():
    print("--- Starting Manual Debug ---")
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
        cur.execute("SELECT count(*) as cnt FROM chunks JOIN documents d ON d.id = chunks.document_id WHERE d.file_name = %s", (TEST_FILE,))
        cnt = cur.fetchone()['cnt']
        print(f"Chunks in DB: {cnt}")

    cleanup()
    print("--- Manual Debug Finished ---")

if __name__ == "__main__":
    run_debug()
