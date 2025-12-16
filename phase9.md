# Phase 8 & 9 Interview Questions

### Q: What is an HNSW Index and why do we need it?
**A:**
- **Definition:** Hierarchical Navigable Small World. It's a graph-based algorithm for approximate nearest neighbor search.
- **Relation to pgvector:** `pgvector` provides the `vector` data type. HNSW is an *index method* provided by the `pgvector` extension. You need both.
- **Benefit:** Without an index, the database performs a "sequential scan" (checking every single vector), which is O(N). With HNSW, search becomes O(log N), making it scalable to millions of chunks.

### Q: How does `lru_cache` work vs. Redis?
**A:**
- **lru_cache:** Stores results in the **RAM** of the running Python process. Fast, simple, but data is lost if the process restarts. Good for single-instance apps.
- **Redis:** An external, in-memory database. Data persists if the Python app restarts and can be shared across multiple workers (e.g., if you scale to 10 servers).
- **Our Implementation:** We started with `lru_cache` for simplicity.

### Q: What is `pyproject.toml` and Ruff?
**A:**
- **pyproject.toml:** The modern standard configuration file for Python projects. It consolidates settings for tools like linters, formatters, and package managers.
- **Ruff:** An extremely fast Python linter and formatter written in Rust. It replaces older tools like Flake8, Black, and isort.
- **Usage here:** We use `pyproject.toml` to configure Ruff's rules (e.g., line length), while still using `requirements.txt` for dependencies.

### Q: What is Query Decomposition (Concurrency)?
**A:**
- **Problem:** Complex questions like "Compare the climate policies of the US and China" require retrieving two distinct sets of information. A single vector search might get a mix or miss one side.
- **Solution:** We ask the LLM to break the question down:
  1. "What are the climate policies of the US?"
  2. "What are the climate policies of China?"
- **Concurrency:** We execute these two searches *in parallel* (concurrently) to save time, then combine the results for the final answer.

### Q: How do we handle Multi-modal content (Images/Tables)?
**A:**
- **Extraction:** We use Docling's OCR and Table Structure recognition to convert images and tables into Markdown text representation.
- **Metadata Enrichment:** During chunking, we detect these elements (e.g., `| --- |` for tables) and flag them in the metadata (`contains_table=True`).
- **Benefit:** This allows the LLM to "read" the table structure and image descriptions as part of the text context, without needing a complex multi-modal vector store.

### Q: Explain the Docker workflow for this project.
**A:**
1.  **Dockerfile (The Blueprint):**
    *   **Builder Stage:** Uses `python:3.10-slim`, installs system tools (`gcc`, `libpq-dev`), downloads Python libraries to a temporary folder. This keeps the final image clean.
    *   **Final Stage:** Copies *only* the installed libraries and our source code. Sets environment variables (`PYTHONPATH`).
    *   **CMD:** Defines the default startup command: `streamlit run src/ui/app.py`.

2.  **docker-compose.yml (The Orchestrator):**
    *   **Service `db`:** Pulls the `pgvector/pgvector` image. Use this instead of standard Postgres so we don't have to manually install the extension.
    *   **Service `app`:** Builds *our* Dockerfile. It says "Wait until `db` is healthy before starting".
    *   **Networking:** Docker creates a private network where `app` can talk to `db` using the hostname `db` (configured in `PG_HOST=db`).
    *   **Volumes:** Maps your local `data/` folder to the container so you don't lose files.

### Q: What is the flow when I run `docker-compose up`?
**A:**
1.  **Network Creation:** Docker creates a bridge network (e.g., `rag_project_default`).
2.  **DB Start:** The Postgres container starts. It initializes the database `rag_db` if it doesn't exist.
3.  **App Build/Start:** Docker builds your Python image (if not built) and starts it.
4.  **Healthcheck:** The App waits for the DB to be ready (`depends_on: condition: service_healthy`).
5.  **Connection:** The Python app connects to `postgres://postgres:password@db:5432/rag_db`.
6.  **Ollama Bridge:** The app connects to your host machine's Ollama via `host.docker.internal`.


