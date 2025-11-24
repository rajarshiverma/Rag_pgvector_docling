# RAG System with Ollama & PostgreSQL

A production-ready Retrieval-Augmented Generation (RAG) system using Docling for document processing, sentence-transformers for embeddings, PostgreSQL with pgvector for storage, and Ollama for LLM inference.

## Features

- **Document Ingestion**: PDF/DOCX processing with Docling
- **Smart Chunking**: Markdown header-based semantic chunking with token-based fallback
- **Vector Search**: PostgreSQL + pgvector for efficient similarity search
- **Multiple LLM Providers**: Ollama (active), Gemini, AWS Bedrock (ready to enable)
- **CLI Interface**: Beautiful Rich-based terminal UI
- **Logging**: Comprehensive logging to `logs/rag.log`

## Prerequisites

- Python 3.11+
- PostgreSQL 14+ with pgvector extension
- Ollama (for local LLM inference)

## Setup

### 1. Database Setup

```sql
CREATE DATABASE rag_db;
CREATE USER rag_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE rag_db TO rag_user;

\c rag_db
CREATE EXTENSION vector;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO rag_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO rag_user;
```

### 2. Install Dependencies

```bash
python -m venv pgdoc
.\pgdoc\Scripts\activate  # Windows
# source pgdoc/bin/activate  # Linux/Mac

pip install -r requirements.txt
```

### 3. Configure Environment

Edit `.env`:
```
PG_HOST=localhost
PG_PORT=5432
PG_DB=rag_db
PG_USER=rag_user
PG_PASSWORD=your_password
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384
LLM_PROVIDER=ollama
OLLAMA_MODEL=deepseek-r1:1.5b
OLLAMA_BASE_URL=http://localhost:11434
```

### 4. Initialize Database Schema

```bash
python -m src.db.init_db
```

### 5. Start Ollama

```bash
ollama serve
ollama pull deepseek-r1:1.5b
```

## Usage

### Ingest Documents

```bash
python src/cli.py ingest --dir data
```

### Query the System

```bash
python src/cli.py query "What causes climate change?"
```

### Reset Database

```bash
python src/cli.py reset
```

## Switching LLM Providers

### Use Gemini

1. Uncomment Gemini imports in `src/llm/llm_client.py`
2. Update `.env`: `LLM_PROVIDER=gemini`
3. Set `GEMINI_API_KEY` in `.env`

### Use AWS Bedrock

1. Uncomment Bedrock imports in `src/llm/llm_client.py`
2. Update `.env`: `LLM_PROVIDER=bedrock`
3. Configure AWS credentials
4. Set `AWS_REGION` and `BEDROCK_MODEL_ID` in `.env`

## Project Structure

```
├── src/
│   ├── cli.py                 # CLI interface
│   ├── config.py              # Configuration
│   ├── db/
│   │   ├── connection.py      # Database connection
│   │   ├── init_db.py         # Schema initialization
│   │   └── ops.py             # Database operations
│   ├── embeddings/
│   │   └── encoder.py         # Embedding model
│   ├── ingestion/
│   │   ├── checksum.py        # File checksums
│   │   ├── chunker.py         # Document chunking
│   │   ├── loader.py          # Docling integration
│   │   └── orchestrator.py    # Ingestion pipeline
│   ├── llm/
│   │   └── llm_client.py      # Multi-provider LLM client
│   ├── retriever/
│   │   └── query.py           # Vector search
│   └── utils/
│       └── logger.py          # Logging utility
├── tests/                     # Test suite
├── data/                      # Document storage
├── logs/                      # Application logs
└── .env                       # Environment configuration
```

## Testing

```bash
# Run end-to-end test
python -m tests.test_end_to_end
```

## Logging

All operations are logged to `logs/rag.log` with timestamps and module names.

## License

MIT
