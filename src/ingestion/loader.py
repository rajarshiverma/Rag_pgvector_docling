from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions

def load_document(file_path: str):
    """
    Loads a document using Docling.
    Enables table structure extraction and image placeholder generation.
    """
    # Configure pipeline options
    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_table_structure = True
    pipeline_options.do_ocr = True  # Enable OCR for images
    pipeline_options.generate_page_images = False # We don't need full page images yet
    
    # Configure converter
    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )
    
    # Convert
    result = converter.convert(file_path)
    return result.document
