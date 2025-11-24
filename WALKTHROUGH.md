# RAG System - Complete Walkthrough

## Table of Contents
1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Implementation Journey](#implementation-journey)
4. [Key Components](#key-components)
5. [Usage Guide](#usage-guide)
6. [Troubleshooting](#troubleshooting)

## System Overview

This is a production-ready RAG (Retrieval-Augmented Generation) system that allows you to:
- Ingest PDF and DOCX documents
- Ask questions in natural language
- Get AI-generated answers based on your documents

**Tech Stack:**
- **Document Processing:** Docling (PDF/DOCX → structured text)
- **Embeddings:** sentence-transformers (all-MiniLM-L6-v2, 384 dimensions)
- **Vector Database:** PostgreSQL + pgvector extension
- **LLM:** Ollama (deepseek-r1:1.5b) with support for Gemini and AWS Bedrock
- **Interface:** Rich-based CLI

## Architecture

```
┌─────────────────┐
│   Documents     │
│  (PDF/DOCX)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Docling       │ ◄── Extracts text, preserves structure
│   Loader        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Chunker       │ ◄── Splits by Markdown headers
│  (Semantic)     │     Falls back to token-based
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Embeddings    │ ◄── sentence-transformers
│   (384-dim)     │     all-MiniLM-L6-v2
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   PostgreSQL    │ ◄── Stores chunks + vectors
│   + pgvector    │     Cosine similarity search
└─────────────────┘
         │
         ▼
┌─────────────────┐
│   User Query    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Retriever     │ ◄── Embeds query, finds top-k
│  (Vector Search)│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   LLM Client    │ ◄── Ollama/Gemini/Bedrock
│   (Streaming)   │     Generates answer from context
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   CLI Output    │ ◄── Rich UI with tables
│   (Rich UI)     │     Streaming markdown
└─────────────────┘
```

## Implementation Journey

### Phase 1-2: Foundation (Checksum & Deduplication)
**Goal:** Ensure we don't re-process unchanged files.

**Implementation:**
- SHA256 checksums for each file
- Database tracks `(filename, checksum)` pairs
- Skip ingestion if checksum matches

**Files:**
- `src/ingestion/checksum.py`
- `src/db/ops.py` (check_document_exists, register_document)
- `src/ingestion/orchestrator.py`

### Phase 3: Document Processing
**Goal:** Convert PDFs/DOCX into searchable chunks.

**Key Decision:** Use Markdown header-based chunking
- Preserves document structure
- Better context than arbitrary splits
- Falls back to token-based for large sections

**Files:**
- `src/ingestion/loader.py` (Docling integration)
- `src/ingestion/chunker.py` (Hybrid chunking)

**Example Output:**
```
Understanding_Climate_Change.pdf → 19 chunks
Each chunk: ~500-4000 characters
Metadata: {source: filename, section: header}
```

### Phase 4: Embeddings
**Goal:** Convert text to vectors for semantic search.

**Key Decision:** Switch from e5-large-v2 to all-MiniLM-L6-v2
- Reason: Faster download (80MB vs 1.5GB)
- Trade-off: Slightly lower accuracy, much faster
- Dimension: 384 (vs 1024)

**Files:**
- `src/embeddings/encoder.py`

**Database Schema:**
```sql
CREATE TABLE chunks (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    chunk_index INT,
    content TEXT,
    embedding vector(384),  -- pgvector type
    metadata JSONB
);
```

### Phase 5: Retrieval
**Goal:** Find relevant chunks for a query.

**Implementation:**
1. Embed the query (same model as chunks)
2. Cosine similarity search: `1 - (embedding <=> query_embedding)`
3. Return top-k results with scores

**Files:**
- `src/retriever/query.py`
- `src/db/ops.py` (search_chunks)

**Example:**
```
Query: "What causes climate change?"
Top Result: Score 0.6135
Content: "Chapter 1: Introduction to Climate Change..."
```

### Phase 6: LLM Integration
**Goal:** Generate natural language answers.

**Key Decision:** Multi-provider architecture
- Active: Ollama (local, fast, free)
- Ready: Gemini (cloud, powerful)
- Ready: AWS Bedrock (enterprise)

**Files:**
- `src/llm/llm_client.py` (provider abstraction)
- `src/cli.py` (Rich UI)

**Prompt Template:**
```
You are a helpful assistant for a RAG system.
Use the following context to answer the question.
If the answer is not in the context, say you don't know.

Context:
{retrieved_chunks}

Question: {user_query}

Answer:
```

### Phase 7: Polish
**Goal:** Production-ready system.

**Additions:**
- Logging to `logs/rag.log`
- End-to-end tests
- Comprehensive README

## Key Components

### 1. Ingestion Pipeline
```python
# src/ingestion/orchestrator.py
ingest_directory("data/")
  ↓
  For each PDF/DOCX:
    1. Calculate checksum
    2. Check if already ingested
    3. If new/modified:
       - Load with Docling
       - Chunk semantically
       - Generate embeddings
       - Store in PostgreSQL
```

### 2. Query Pipeline
```python
# src/cli.py query command
query("What causes climate change?")
  ↓
  1. Embed query → vector(384)
  2. Search PostgreSQL → top 5 chunks
  3. Format context
  4. Call LLM (streaming)
  5. Display answer + sources
```

### 3. Database Operations
```python
# src/db/ops.py
check_document_exists(filename, checksum) → bool
register_document(filename, path, checksum) → UUID
insert_chunks(doc_id, chunks) → None
search_chunks(query_embedding, limit) → List[Dict]
```

## Usage Guide

### Initial Setup
```bash
# 1. Database
createdb rag_db
psql rag_db -c "CREATE EXTENSION vector;"

# 2. Python environment
python -m venv pgdoc
.\pgdoc\Scripts\activate
pip install -r requirements.txt

# 3. Initialize schema
python -m src.db.init_db

# 4. Start Ollama
ollama serve
ollama pull deepseek-r1:1.5b
```

### Daily Usage
```bash
# Ingest new documents
python src/cli.py ingest --dir data/

# Ask questions
python src/cli.py query "What is climate change?"

# Clear database
python src/cli.py reset
```

### Switching LLM Providers

**To Gemini:**
1. Edit `src/llm/llm_client.py`: Uncomment Gemini imports
2. Edit `.env`: `LLM_PROVIDER=gemini`
3. Add your API key: `GEMINI_API_KEY=...`

**To AWS Bedrock:**
1. Edit `src/llm/llm_client.py`: Uncomment Bedrock imports
2. Edit `.env`: `LLM_PROVIDER=bedrock`
3. Configure AWS credentials
4. Set region and model ID in `.env`

## Troubleshooting

### Issue: "Permission denied for table documents"
**Solution:** Run `grant_permissions.sql` as postgres user

### Issue: Ollama connection refused
**Solution:** Ensure Ollama is running: `ollama serve`

### Issue: Slow ingestion
**Cause:** Docling downloads models on first run (~40MB)
**Solution:** Wait for one-time download to complete

### Issue: Low retrieval scores
**Cause:** Query and documents use different terminology
**Solution:** Rephrase query or add more documents

### Issue: Out of memory
**Cause:** Large PDF with many images
**Solution:** Increase system RAM or process smaller batches

## Performance Metrics

**Ingestion:**
- Understanding_Climate_Change.pdf (10 pages) → ~60 seconds
- Breakdown: Docling (50s), Chunking (1s), Embeddings (5s), DB (4s)

**Query:**
- Embedding: ~0.5s
- Vector search: ~0.1s
- LLM generation: ~5-10s (streaming)

**Storage:**
- 1 document (10 pages) → 19 chunks
- Database size: ~2MB per document

## Future Enhancements

1. **Performance:**
   - Add HNSW index for faster vector search
   - Implement query caching
   - Batch embedding generation

2. **Features:**
   - Multi-modal support (images, tables)
   - Conversation history
   - Source citation in answers
   - Web UI (Streamlit/Gradio)

3. **Quality:**
   - Evaluation metrics (RAGAS)
   - A/B testing different chunking strategies
   - Fine-tune embedding model

4. **Scale:**
   - Distributed ingestion
   - Sharded vector database
   - Load balancing for LLM calls

## Conclusion

This RAG system demonstrates a complete pipeline from document ingestion to AI-powered question answering. The modular architecture allows easy swapping of components (LLM providers, embedding models, etc.) while maintaining a clean separation of concerns.

**Key Takeaways:**
- Semantic chunking > arbitrary splits
- Smaller embeddings = faster, good enough for most use cases
- Local LLMs (Ollama) = privacy + cost savings
- Logging + testing = production-ready
