import unittest
import os
from src.ingestion.orchestrator import ingest_directory
from src.retriever.query import retrieve_similar_chunks
from src.db.connection import get_cursor

class TestEndToEnd(unittest.TestCase):
    
    def test_full_pipeline(self):
        """
        Test the complete RAG pipeline:
        1. Verify data exists (from previous ingestion)
        2. Query the system
        3. Verify results are relevant
        """
        print("\n=== End-to-End Pipeline Test ===\n")
        
        # Check that we have data
        with get_cursor() as cur:
            cur.execute("SELECT COUNT(*) as cnt FROM documents")
            doc_count = cur.fetchone()['cnt']
            self.assertGreater(doc_count, 0, "No documents in database. Run ingestion first.")
            print(f"✅ Found {doc_count} document(s) in database")
            
            cur.execute("SELECT COUNT(*) as cnt FROM chunks")
            chunk_count = cur.fetchone()['cnt']
            self.assertGreater(chunk_count, 0, "No chunks in database")
            print(f"✅ Found {chunk_count} chunk(s) in database")
        
        # Test retrieval
        query = "What causes climate change?"
        print(f"\n🔍 Testing query: '{query}'")
        results = retrieve_similar_chunks(query, limit=3)
        
        self.assertGreater(len(results), 0, "Query returned no results")
        print(f"✅ Retrieved {len(results)} results")
        
        # Verify result structure
        for i, result in enumerate(results, 1):
            self.assertIn('content', result)
            self.assertIn('metadata', result)
            self.assertIn('score', result)
            print(f"\nResult {i}:")
            print(f"  Score: {result['score']:.4f}")
            print(f"  Content preview: {result['content'][:100]}...")
        
        # Verify scores are reasonable (should be > 0 for semantic similarity)
        top_score = results[0]['score']
        self.assertGreater(top_score, 0, "Top result has non-positive score")
        print(f"\n✅ Top result score: {top_score:.4f}")
        
        print("\n=== All Tests Passed ===\n")

if __name__ == '__main__':
    unittest.main()
