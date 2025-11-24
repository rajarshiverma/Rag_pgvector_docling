from docling.document_converter import DocumentConverter

def load_document(file_path: str):
    """
    Loads a document (PDF/DOCX) using Docling and returns the parsed document object.
    """
    converter = DocumentConverter()
    result = converter.convert(file_path)
    return result.document
