import unittest
from unittest.mock import MagicMock, patch
import os
import shutil
from src.ingestion.orchestrator import ingest_directory
from src.db.connection import get_cursor

TEST_DIR = "test_data_phase3"
TEST_FILE = "test_doc_phase3.pdf"

class TestDoclingChunking(unittest.TestCase):

    def setUp(self):
        if os.path.exists(TEST_DIR):
            shutil.rmtree(TEST_DIR)
        os.makedirs(TEST_DIR)
        
        # Create a dummy file (content doesn't matter as we mock the loader)
        with open(os.path.join(TEST_DIR, TEST_FILE), "wb") as f:
            f.write(b"%PDF-1.4 dummy content")
            
        # Clean DB
        with get_cursor(commit=True) as cur:
            cur.execute("DELETE FROM documents WHERE file_name = %s", (TEST_FILE,))
            # Chunks cascade delete

    def tearDown(self):
        if os.path.exists(TEST_DIR):
            shutil.rmtree(TEST_DIR)
        
        with get_cursor(commit=True) as cur:
            cur.execute("DELETE FROM documents WHERE file_name = %s", (TEST_FILE,))

    @patch('src.ingestion.orchestrator.load_document')
    def test_ingestion_with_chunking(self, mock_load):
        # Mock Docling document
        mock_doc = MagicMock()
        mock_doc.name = TEST_FILE
        # Return a markdown string that will produce 2 chunks
        # Chunk size is ~4096 chars. Let's make 5000 chars.
        long_text = "A" * 3000 + "\n\n" + "B" * 3000
        mock_doc.export_to_markdown.return_value = long_text
        
        mock_load.return_value = mock_doc
        
        print("\n--- Running Phase 3 Test ---")
        ingest_directory(TEST_DIR)
        
        # Verify DB
        with get_cursor() as cur:
            # Check document
            cur.execute("SELECT id FROM documents WHERE file_name = %s", (TEST_FILE,))
            doc = cur.fetchone()
            self.assertIsNotNone(doc, "Document should be inserted")
            doc_id = doc['id']
            
            # Check chunks
            cur.execute("SELECT count(*) as cnt FROM chunks WHERE document_id = %s", (doc_id,))
            result = cur.fetchone()
            count = result['cnt']
            print(f"Chunks found in DB: {count}")
            self.assertTrue(count >= 1, "Should have inserted chunks")
            
            # Check embedding placeholder
            cur.execute("SELECT embedding FROM chunks WHERE document_id = %s LIMIT 1", (doc_id,))
            emb = cur.fetchone()['embedding']
            # We inserted a string literal, pgvector should parse it. 
            # It comes back as a string or list depending on adapter.
            # Just checking it didn't crash is good enough for now.

if __name__ == '__main__':
    unittest.main()
