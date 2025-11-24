import unittest
from unittest.mock import MagicMock, patch
import os
import shutil
from src.ingestion.orchestrator import ingest_directory
from src.db.connection import get_cursor
from src.config import EMBEDDING_DIMENSION

TEST_DIR = "test_data_phase4"
TEST_FILE = "test_doc_phase4.pdf"

class TestEmbeddings(unittest.TestCase):

    def setUp(self):
        if os.path.exists(TEST_DIR):
            shutil.rmtree(TEST_DIR)
        os.makedirs(TEST_DIR)
        
        with open(os.path.join(TEST_DIR, TEST_FILE), "wb") as f:
            f.write(b"%PDF-1.4 dummy content")
            
        with get_cursor(commit=True) as cur:
            cur.execute("DELETE FROM documents WHERE file_name = %s", (TEST_FILE,))

    def tearDown(self):
        if os.path.exists(TEST_DIR):
            shutil.rmtree(TEST_DIR)
        
        with get_cursor(commit=True) as cur:
            cur.execute("DELETE FROM documents WHERE file_name = %s", (TEST_FILE,))

    @patch('src.ingestion.orchestrator.load_document')
    def test_embedding_generation(self, mock_load):
        # Mock Docling
        mock_doc = MagicMock()
        mock_doc.name = TEST_FILE
        mock_doc.export_to_markdown.return_value = "# Section 1\nContent 1.\n\n# Section 2\nContent 2."
        mock_load.return_value = mock_doc
        
        print("\n--- Running Phase 4 Test ---")
        ingest_directory(TEST_DIR)
        
        # Verify DB
        with get_cursor() as cur:
            cur.execute("SELECT id FROM documents WHERE file_name = %s", (TEST_FILE,))
            doc = cur.fetchone()
            self.assertIsNotNone(doc)
            doc_id = doc['id']
            
            # Check chunks and embeddings
            cur.execute("SELECT embedding FROM chunks WHERE document_id = %s", (doc_id,))
            rows = cur.fetchall()
            self.assertTrue(len(rows) >= 2)
            
            # Check embedding dimension
            # pgvector returns a string representation or list depending on driver
            # Let's check if it's not the dummy zero vector
            vec = rows[0]['embedding']
            print(f"Vector retrieved (type {type(vec)}): {str(vec)[:50]}...")
            
            # If it's a string, parse it
            if isinstance(vec, str):
                import json
                vec = json.loads(vec)
                
            self.assertEqual(len(vec), EMBEDDING_DIMENSION, f"Embedding dimension mismatch. Expected {EMBEDDING_DIMENSION}, got {len(vec)}")
            
            # Check it's not all zeros (highly unlikely for real text)
            self.assertTrue(any(x != 0 for x in vec), "Embedding is all zeros!")

if __name__ == '__main__':
    unittest.main()
