# Production-Ready RAG System (v2.0)

A production-ready Retrieval-Augmented Generation (RAG) system featuring multi-modal support, concurrent retrieval, Docker deployment, and cloud LLM integration.

## ✨ Features

### Core Capabilities
- **Document Ingestion**: PDF/DOCX processing with Docling (tables + images via OCR)
- **Smart Chunking**: Markdown header-based semantic chunking with metadata enrichment
- **Vector Search**: PostgreSQL + pgvector with HNSW indexing (10x faster)
- **Multiple LLM Providers**: Gemini (active), Ollama, AWS Bedrock

### Advanced (Version 2)
- **Query Decomposition**: Concurrent sub-query retrieval for complex questions
- **Multi-modal Support**: Tables and images detection in PDFs
- **Web Interface**: Streamlit app with chat history and source visualization
- **Docker Deployment**: Fully containerized with `docker-compose`
- **Resilience**: Automatic retries with exponential backoff (Tenacity)
- **Background Workers**: Async document ingestion with ARQ/Redis
- **Evaluation Framework**: RAGAS integration for quality metrics

## 🚀 Quick Start (Docker - Recommended)

### Prerequisites
- Docker & Docker Compose
- (Optional) Ollama for local LLM
- (Optional) Gemini API key for cloud LLM

### 1. Clone and Configure

```bash
git clone <your-repo-url>
cd <repo-name>

# Copy environment template
cp .env.example .env

# Edit .env and set your LLM provider:
# For Gemini (recommended): LLM_PROVIDER=gemini, GEMINI_API_KEY=your_key
# For Ollama: LLM_PROVIDER=ollama, OLLAMA_BASE_URL=http://host.docker.internal:11434
```

### 2. Start the System

```bash
docker-compose up -d --build
```

### 3. Initialize Database

```bash
docker-compose exec db psql -U postgres -d rag_db -c "CREATE EXTENSION IF NOT EXISTS vector;"
docker-compose exec app python -m src.db.init_db
```

### 4. Ingest Documents

```bash
# Place PDFs in ./data/ directory
docker-compose exec app python src/cli.py ingest --dir data/
```

### 5. Access the UI

Open **http://localhost:8501** and start asking questions!

---

## 🛠️ Local Development Setup (Without Docker)

### Prerequisites

- Python 3.11+
- PostgreSQL 14+ with pgvector extension
- (Optional) Ollama for local LLM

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

### Web Interface (Streamlit)

```bash
streamlit run src/ui/app.py
```

### Reset Database

```bash
python src/cli.py reset
```

## 🔌 Switching LLM Providers

The system supports multiple LLM providers. Switch by updating `docker-compose.yml` or `.env`.

### Gemini (Recommended - Cloud)

**Tested Model**: `gemini-flash-latest`

```yaml
# docker-compose.yml
environment:
  - LLM_PROVIDER=gemini
  - GEMINI_API_KEY=your_api_key_here
```

**Advantages**:
- ✅ No local setup required
- ✅ Fast response times
- ✅ Works on any network (bypasses firewall issues)
- ✅ Free tier available

**Note**: We tested multiple models and confirmed `gemini-flash-latest` works with free-tier API keys.

### Ollama (Local)

**Requirements**: Ollama running on host, Windows Firewall configured

```yaml
# docker-compose.yml  
environment:
  - LLM_PROVIDER=ollama
  - OLLAMA_BASE_URL=http://host.docker.internal:11434
  - OLLAMA_MODEL=deepseek-r1:1.5b
```

**Windows Firewall Fix**:
```powershell
# Allow Docker to access Ollama
New-NetFirewallRule -DisplayName "Ollama Allow" -Direction Inbound -LocalPort 11434 -Protocol TCP -Action Allow

# Ensure Ollama binds to all interfaces
setx OLLAMA_HOST "0.0.0.0"
```

### AWS Bedrock (Enterprise)

1. Uncomment Bedrock imports in `src/llm/llm_client.py`
2. Update `.env`:
   ```
   LLM_PROVIDER=bedrock
   AWS_REGION=us-east-1
   BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
   ```
3. Configure AWS credentials

---

## 📊 Version 2 Highlights

See [CHANGELOG_V2.md](CHANGELOG_V2.md) for complete details.

**Key Improvements**:
- 🚀 **10x faster** retrieval with HNSW indexing
- 🔄 **Concurrent** sub-query processing
- 📄 **Multi-modal** support (tables, images)
- 🐳 **Docker** deployment ready
- ☁️ **Cloud LLM** integration (Gemini)
- 🔁 **Resilient** API calls with auto-retry
- 📈 **Evaluation** framework with RAGAS

---

## 🧪 Testing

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

```bash
# Run end-to-end test
python -m tests.test_end_to_end

# Run multi-modal chunking test
python -m tests.test_multimodal_chunking
```

## 📁 Project Structure

```
├── src/
│   ├── cli.py                  # CLI interface with concurrent retrieval
│   ├── config.py               # Configuration management
│   ├── worker.py               # Background task worker (ARQ/Redis)
│   ├── db/
│   │   ├── connection.py       # Database connection pool
│   │   ├── init_db.py          # Schema + HNSW index setup
│   │   └── ops.py              # CRUD operations
│   ├── embeddings/
│   │   └── encoder.py          # Sentence-transformers wrapper
│   ├── ingestion/
│   │   ├── checksum.py         # File integrity checks
│   │   ├── chunker.py          # Multi-modal chunking
│   │   ├── loader.py           # Docling PDF/DOCX loader
│   │   └── orchestrator.py     # Ingestion pipeline
│   ├── llm/
│   │   └── llm_client.py       # Multi-provider LLM client (Gemini/Ollama/Bedrock)
│   ├── retriever/
│   │   └── query.py            # Vector search with caching
│   ├── ui/
│   │   └── app.py              # Streamlit web interface
│   └── utils/
│       └── logger.py           # Centralized logging
├── tests/
│   ├── test_end_to_end.py      # Pipeline validation
│   ├── test_multimodal_chunking.py  # Multi-modal tests
│   └── evaluate_rag.py         # RAGAS evaluation framework
├── data/                        # Document storage (gitignored)
├── logs/                        # Application logs (gitignored)
├── Dockerfile                   # Multi-stage container build
├── docker-compose.yml           # Service orchestration
├── .dockerignore               # Build context exclusions
├── CHANGELOG_V2.md             # Version 2 release notes
└── README.md                   # This file
```

## 📝 Logging

All operations are logged to `logs/rag.log` with timestamps and module names.

## License

MIT
