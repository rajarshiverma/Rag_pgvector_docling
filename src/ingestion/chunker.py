from typing import List, Dict
import uuid

# Approximate token count (characters / 4)
MAX_CHUNK_SIZE = 1024 * 4 
OVERLAP = 128 * 4

def chunk_document(doc) -> List[Dict]:
    """
    Chunks a Docling document using a hybrid strategy:
    1. Split by headers (sections).
    2. If a section is too large, split recursively.
    """
    chunks = []
    
    # Iterate over the main text elements
    # Docling's structure can be complex, for now we'll iterate linearly 
    # and group by headers if possible, or just simple text iteration.
    # Note: This is a simplified implementation. Docling's export_to_markdown 
    # or iterating over `doc.texts` might be easier.
    
    # Let's use a simpler approach: Export to Markdown and chunk that, 
    # OR iterate over structural elements if available.
    # For this phase, let's try to use the text elements directly.
    
    current_chunk_text = ""
    current_metadata = {"source": doc.name}
    
    # Docling 2.0+ usually has a list of elements
    # We will iterate and accumulate text until a header is found or size limit reached
    
    # Fallback: simple text accumulation for now to ensure it works
    # We can refine this to use specific Docling structure attributes later
    
    full_text = doc.export_to_markdown()
    
    # Improved Strategy: Split by Markdown headers to preserve section context
    # We split by lines that start with '#' (headers)
    import re
    
    # Split by headers (level 1-3), keeping the delimiter
    # Pattern: Look for newline followed by one or more # and a space
    sections = re.split(r'(\n#{1,3} .*?)\n', full_text)
    
    current_chunk = ""
    
    for section in sections:
        if not section.strip():
            continue
            
        # If adding this section exceeds max size, save current chunk
        if len(current_chunk) + len(section) < MAX_CHUNK_SIZE:
            current_chunk += section
        else:
            # Save current chunk if it has content
            if current_chunk.strip():
                # Enrich metadata
                chunk_metadata = current_metadata.copy()
                if "| --- |" in current_chunk:
                    chunk_metadata["contains_table"] = True
                if "![" in current_chunk:
                    chunk_metadata["contains_image"] = True

                chunks.append({
                    "content": current_chunk.strip(),
                    "metadata": chunk_metadata
                })
            
            # Handle the new section
            if len(section) > MAX_CHUNK_SIZE:
                # If the section itself is huge, fall back to sliding window
                start = 0
                while start < len(section):
                    end = start + MAX_CHUNK_SIZE
                    sub_chunk = section[start:end]
                    chunks.append({
                        "content": sub_chunk.strip(),
                        "metadata": current_metadata.copy() # Copy to avoid reference issues
                    })
                    start += (MAX_CHUNK_SIZE - OVERLAP)
                current_chunk = ""
            else:
                current_chunk = section
    
    # Add remaining
    if current_chunk.strip():
        # Enrich metadata
        chunk_metadata = current_metadata.copy()
        if "| --- |" in current_chunk:
            chunk_metadata["contains_table"] = True
        if "![" in current_chunk:
            chunk_metadata["contains_image"] = True
            
        chunks.append({
            "content": current_chunk.strip(),
            "metadata": chunk_metadata
        })
        
    return chunks
