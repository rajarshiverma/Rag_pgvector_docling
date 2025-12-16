import unittest
from unittest.mock import MagicMock
from src.ingestion.chunker import chunk_document

class TestMultimodalChunking(unittest.TestCase):
    def test_table_detection(self):
        # Mock a Docling document
        mock_doc = MagicMock()
        mock_doc.name = "test_doc.pdf"
        # Simulate export_to_markdown output with a table
        mock_doc.export_to_markdown.return_value = """
# Section 1
Here is some text.

| Column 1 | Column 2 |
| --- | --- |
| Value 1 | Value 2 |

End of section.
"""
        chunks = chunk_document(mock_doc)
        
        # Verify we got chunks
        self.assertTrue(len(chunks) > 0)
        
        # Verify at least one chunk has contains_table=True
        has_table = any(c['metadata'].get('contains_table') for c in chunks)
        self.assertTrue(has_table, "Failed to detect table in chunk")
        
    def test_image_detection(self):
        # Mock a Docling document
        mock_doc = MagicMock()
        mock_doc.name = "test_doc.pdf"
        # Simulate export_to_markdown output with an image
        mock_doc.export_to_markdown.return_value = """
# Section 2
Look at this image:
![Image: A beautiful sunset]
End of section.
"""
        chunks = chunk_document(mock_doc)
        
        # Verify we got chunks
        self.assertTrue(len(chunks) > 0)
        
        # Verify at least one chunk has contains_image=True
        has_image = any(c['metadata'].get('contains_image') for c in chunks)
        self.assertTrue(has_image, "Failed to detect image in chunk")

if __name__ == '__main__':
    unittest.main()
