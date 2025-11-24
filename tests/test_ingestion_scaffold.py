import os
import shutil
from src.ingestion.orchestrator import ingest_directory
from src.db.connection import get_cursor

TEST_DIR = "test_data"
TEST_FILE = "test_doc.pdf"

def setup():
    if os.path.exists(TEST_DIR):
        shutil.rmtree(TEST_DIR)
    os.makedirs(TEST_DIR)
    
    # Create a dummy PDF file
    with open(os.path.join(TEST_DIR, TEST_FILE), "wb") as f:
        f.write(b"Initial content")

def cleanup():
    if os.path.exists(TEST_DIR):
        shutil.rmtree(TEST_DIR)
    
    # Clean up DB
    with get_cursor(commit=True) as cur:
        cur.execute("DELETE FROM documents WHERE file_name = %s", (TEST_FILE,))

def test_ingestion_flow():
    print("--- Starting Ingestion Test ---")
    setup()
    
    print("\n1. Initial Ingestion:")
    ingest_directory(TEST_DIR)
    
    print("\n2. Re-run (Should Skip):")
    ingest_directory(TEST_DIR)
    
    print("\n3. Modify File and Re-run (Should Ingest):")
    with open(os.path.join(TEST_DIR, TEST_FILE), "wb") as f:
        f.write(b"Modified content")
    ingest_directory(TEST_DIR)
    
    cleanup()
    print("\n--- Test Completed ---")

if __name__ == "__main__":
    test_ingestion_flow()
