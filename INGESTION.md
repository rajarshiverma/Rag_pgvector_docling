# Document Ingestion Guide

## Overview

This document explains how the RAG system ingests documents, the workflow, and how to manage the ingestion process.

---

## Current Approach: Manual On-Demand Ingestion

**Version 2 Design**: Users manually trigger ingestion via CLI commands. This provides **full control** and **transparency** over when documents are processed.

**Version 3 Roadmap**: Automatic ingestion with file watchers (planned feature).

---

## Ingestion Workflow

### Step-by-Step Process

```
1. User places PDFs in ./data/ directory
         ↓
2. User runs: docker-compose exec app python src/cli.py ingest --dir data/
         ↓
3. Orchestrator (src/ingestion/orchestrator.py) scans directory
         ↓
4. For each file:
    ├─ Calculate SHA256 checksum (src/ingestion/checksum.py)
    ├─ Query DB: Is this checksum already ingested?
    │   ├─ YES → Skip file (log: "⏭️ Skipping (already ingested)")
    │   └─ NO → Continue to next step
    ↓
5. Load document with Docling (src/ingestion/loader.py)
    ├─ Extract text, tables, images
    ├─ Enable OCR (Optical Character Recognition)
    ├─ Detect table structures
    ├─ Convert to Markdown
    ↓
6. Chunk document (src/ingestion/chunker.py)
    ├─ Strategy 1: Split by markdown headers (## sections)
    ├─ Strategy 2: If no headers, use token-based splitting (512 tokens with 50 overlap)
    ├─ Add metadata: file_name, page, section, contains_table, contains_image
    ↓
7. Generate embeddings (src/embeddings/encoder.py)
    ├─ Model: sentence-transformers/all-MiniLM-L6-v2
    ├─ Dimension: 384
    ├─ Batch processing for efficiency
    ↓
8. Insert into PostgreSQL (src/db/ops.py)
    ├─ Table: documents (file metadata + checksum)
    ├─ Table: chunks (text content + embeddings + metadata)
    ↓
9. Log success: "✅ Registered document: filename.pdf (ID: uuid)"
```

---

## Commands

### Docker (Recommended)

```bash
# Ingest all PDFs in ./data/
docker-compose exec app python src/cli.py ingest --dir data/

# Ingest a specific file
docker-compose exec app python src/cli.py ingest --file data/my_document.pdf

# Check ingestion status (query database)
docker-compose exec db psql -U postgres -d rag_db -c "SELECT file_name, ingested_at FROM documents;"
```

### Local Development

```bash
# Ingest directory
python src/cli.py ingest --dir data/

# Reset database (delete all documents and chunks)
python src/cli.py reset
```

---

## Smart De-Duplication (Checksum-Based)

### How It Works

The system uses **SHA256 checksums** to detect duplicate files:

```python
# src/ingestion/checksum.py
def calculate_checksum(file_path: str) -> str:
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()
```

**Database Check**:
```python
# src/ingestion/orchestrator.py
checksum = calculate_checksum(file_path)
if is_already_ingested(checksum):
    logger.info(f"⏭️ Skipping (already ingested): {file_name}")
    continue
```

### Benefits

✅ **No duplicate processing** - Same file won't be processed twice  
✅ **Fast skipping** - O(1) checksum lookup in database  
✅ **Handles renames** - File renamed but content same → skipped  
✅ **Detects changes** - File edited → new checksum → re-ingested  

### Example

```bash
# First run: Ingests "report.pdf"
docker-compose exec app python src/cli.py ingest --dir data/
# Output: ✅ Registered document: report.pdf (ID: abc-123)

# Second run: Skips "report.pdf" (already ingested)
docker-compose exec app python src/cli.py ingest --dir data/
# Output: ⏭️ Skipping (already ingested): report.pdf

# User edits "report.pdf" and saves
docker-compose exec app python src/cli.py ingest --dir data/
# Output: ✅ Registered document: report.pdf (ID: def-456)  # New ID!
```

---

## Supported File Types

| Format | Extension | Supported | Notes |
|--------|-----------|-----------|-------|
| PDF | `.pdf` | ✅ Yes | Includes OCR for scanned PDFs |
| Word | `.docx` | ✅ Yes | Modern Office format |
| Word (Legacy) | `.doc` | ❌ No | Convert to `.docx` first |
| Text | `.txt` | ❌ No | Planned for v3 |
| Markdown | `.md` | ❌ No | Planned for v3 |

---

## Multi-Modal Features

### Tables

**Detection**: Docling extracts tables and converts them to Markdown format.

**Example**:
```markdown
| Year | Temperature Anomaly |
|------|---------------------|
| 2020 | +1.2°C              |
| 2021 | +1.3°C              |
```

**Metadata**: Chunks containing tables have `contains_table: true`.

### Images

**Detection**: Docling performs OCR on images within PDFs.

**Example**: If a PDF has an image with text "Climate Change Effects", that text is extracted.

**Metadata**: Chunks containing images have `contains_image: true`.

---

## Performance Metrics

### Typical Ingestion Time

| File Size | Pages | Tables | Images | Time (CPU) | Time (Docker) |
|-----------|-------|--------|--------|------------|---------------|
| 1 MB | 10 | 2 | 5 | ~30s | ~45s |
| 5 MB | 50 | 10 | 20 | ~90s | ~120s |
| 10 MB | 100 | 20 | 50 | ~180s | ~240s |

**Factors Affecting Speed**:
- CPU: Embedding generation (sentence-transformers)
- I/O: Reading large PDFs
- OCR: Processing images (most expensive step)

### Database Storage

**Typical Size** (per 10-page document):
- Documents table: ~1 KB
- Chunks table: ~15-25 rows × ~2 KB = **30-50 KB**
- Embeddings: 25 rows × 384 floats × 4 bytes = **38 KB**
- **Total**: ~70-90 KB per document

---

## Monitoring Ingestion

### Check Document Count

```bash
docker-compose exec db psql -U postgres -d rag_db -c "SELECT COUNT(*) FROM documents;"
```

### Check Chunk Count

```bash
docker-compose exec db psql -U postgres -d rag_db -c "SELECT COUNT(*) FROM chunks;"
```

### View Recent Ingestions

```bash
docker-compose exec db psql -U postgres -d rag_db -c "SELECT file_name, ingested_at FROM documents ORDER BY ingested_at DESC LIMIT 10;"
```

### Check Logs

```bash
# Docker
docker logs rag_app | grep "Ingestion"

# Local
cat logs/rag.log | grep "ingest"
```

---

## Troubleshooting

### Issue: "libGL.so.1: cannot open shared object file"

**Cause**: Missing OpenGL libraries for Docling's OCR.

**Fix**: Already fixed in `Dockerfile`:
```dockerfile
RUN apt-get install -y libgl1 libglib2.0-0
```

Rebuild: `docker-compose up -d --build`

---

### Issue: Ingestion Hangs on Large PDFs

**Cause**: Docling OCR processing images.

**Solution**:
1. Check logs: `docker logs rag_app`
2. Wait (OCR is slow but accurate)
3. Disable OCR if not needed (edit `src/ingestion/loader.py`):
   ```python
   pipeline_options = PdfPipelineOptions(
       do_ocr=False,  # Disable OCR
       do_table_structure=True,
   )
   ```

---

### Issue: Chunks Not Retrieved in Queries

**Cause**: Embeddings might not have been generated.

**Fix**: Check chunk count:
```bash
docker-compose exec db psql -U postgres -d rag_db -c "SELECT COUNT(*) FROM chunks WHERE embedding IS NOT NULL;"
```

If count is 0, re-run ingestion.

---

## Automatic Ingestion (Version 3 - Planned)

### Proposed Methods

#### 1. File Watcher (Real-time)

**Trigger**: Detects new files in `./data/` automatically.

**Implementation**:
```python
# src/watcher.py
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class PDFHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.src_path.endswith('.pdf'):
            ingest_file(event.src_path)
```

**Pros**:
- ✅ Real-time ingestion (< 1 second latency)
- ✅ No manual commands

**Cons**:
- ❌ Extra background process
- ❌ Harder to debug

---

#### 2. Scheduled Background Worker (Batch)

**Trigger**: Cron job runs every 5 minutes.

**Implementation**:
```bash
*/5 * * * * docker-compose exec app python src/cli.py ingest --dir data/
```

**Pros**:
- ✅ Simple setup (one cron line)
- ✅ Handles batches efficiently

**Cons**:
- ❌ Up to 5-minute delay
- ❌ Wastes resources if no new files

---

#### 3. UI Upload Button (User-Triggered)

**Trigger**: User uploads PDF via Streamlit UI.

**Implementation** (Streamlit):
```python
uploaded_file = st.file_uploader("Upload PDF", type=['pdf'])
if uploaded_file:
    save_to_data_dir(uploaded_file)
    ingest_file(uploaded_file.name)
    st.success("Ingested!")
```

**Pros**:
- ✅ User-friendly
- ✅ Immediate feedback

**Cons**:
- ❌ Still manual (not automatic)

---

### Recommendation for V3

Combine **File Watcher** (for automatic) + **UI Upload** (for one-off files).

---

## Summary

| Aspect | Current (v2) | Future (v3) |
|--------|--------------|-------------|
| **Trigger** | Manual CLI | Automatic file watcher |
| **Files** | Place in `data/`, run command | Drop in `data/`, auto-ingests |
| **De-duplication** | Checksum-based (smart) | Same |
| **Multi-modal** | Tables + images (OCR) | Same + audio/video |
| **Monitoring** | Logs + SQL queries | Dashboard (Streamlit) |

---

## Best Practices

1. **Organize Files**: Use subdirectories in `data/` (e.g., `data/climate/`, `data/reports/`)
2. **Verify Before Ingestion**: Check file is valid PDF (not corrupted)
3. **Monitor Logs**: Track ingestion progress in `logs/rag.log`
4. **Clean Up**: Use `reset` command to clear database during testing
5. **Backup**: Export database before mass re-ingestion:
   ```bash
   docker-compose exec db pg_dump -U postgres rag_db > backup.sql
   ```

---

## Reference

- **Orchestrator**: `src/ingestion/orchestrator.py`
- **Loader**: `src/ingestion/loader.py` (Docling integration)
- **Chunker**: `src/ingestion/chunker.py` (Multi-modal detection)
- **Checksum**: `src/ingestion/checksum.py` (SHA256)
- **CLI**: `src/cli.py` (User interface)

---

**Version**: 2.0  
**Last Updated**: December 2025
