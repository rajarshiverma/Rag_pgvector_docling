import unittest
from unittest.mock import MagicMock, patch
import os
import shutil
from src.ingestion.orchestrator import ingest_directory
from src.retriever.query import retrieve_similar_chunks
from src.db.connection import get_cursor

TEST_DIR = "test_data_phase5"
TEST_FILE = "test_doc_phase5.pdf"

class TestRetrieval(unittest.TestCase):

    def setUp(self):
        if os.path.exists(TEST_DIR):
            shutil.rmtree(TEST_DIR)
        os.makedirs(TEST_DIR)
        
        with open(os.path.join(TEST_DIR, TEST_FILE), "wb") as f:
            f.write(b"dummy content")
            
        with get_cursor(commit=True) as cur:
            cur.execute("DELETE FROM documents WHERE file_name = %s", (TEST_FILE,))

    def tearDown(self):
        if os.path.exists(TEST_DIR):
            shutil.rmtree(TEST_DIR)
        
        with get_cursor(commit=True) as cur:
            cur.execute("DELETE FROM documents WHERE file_name = %s", (TEST_FILE,))

    @patch('src.ingestion.orchestrator.load_document')
    def test_retrieval_accuracy(self, mock_load):
        # Mock Docling to return distinct semantic content
        mock_doc = MagicMock()
        mock_doc.name = TEST_FILE
        # Create two distinct sections
        mock_doc.export_to_markdown.return_value = (
            "# Apple\nApples are red and grow on trees.\n\n"
            "# Ocean\nThe ocean is deep and full of water."
        )
        mock_load.return_value = mock_doc
        
        print("\n--- Ingesting Data for Retrieval Test ---")
        ingest_directory(TEST_DIR)
        
        print("\n--- Running Query: 'fruit' ---")
        results = retrieve_similar_chunks("fruit", limit=1)
        
        self.assertTrue(len(results) > 0, "Should return at least one result")
        top_match = results[0]
        print(f"Top match: {top_match['content']}")
        print(f"Score: {top_match['score']}")
        
        # 'fruit' should match 'Apple' content much better than 'Ocean'
        self.assertIn("Apple", top_match['content'])
        
        print("\n--- Running Query: 'water' ---")
        results = retrieve_similar_chunks("water", limit=1)
        top_match = results[0]
        print(f"Top match: {top_match['content']}")
        
        self.assertIn("Ocean", top_match['content'])

if __name__ == '__main__':
    unittest.main()
