# RAG System Interview Questions & Answers

## Phase 1-7: Core RAG Concepts

### Q: Why use PostgreSQL with `pgvector` instead of a dedicated vector database like Pinecone or Weaviate?
**A:**
- **Simplicity:** Keeps data (relational) and vectors in the same place. No need to manage two separate databases.
- **ACID Compliance:** PostgreSQL offers strong transactional guarantees.
- **Cost:** Open-source and self-hostable.
- **Filtering:** You can easily combine vector search with standard SQL metadata filtering (e.g., `WHERE author = 'X' AND embedding <=> query < 0.5`).

### Q: What is the difference between Cosine Similarity and Euclidean Distance?
**A:**
- **Cosine Similarity:** Measures the *angle* between two vectors. It cares about orientation, not magnitude. Best for normalized embeddings (like those from `sentence-transformers`).
- **Euclidean Distance (L2):** Measures the straight-line distance between points. Cares about magnitude.
- **In `pgvector`:** The `<=>` operator computes cosine distance (1 - cosine similarity).

### Q: Why did we choose `all-MiniLM-L6-v2` (384d) over `e5-large-v2` (1024d)?
**A:**
- **Latency vs. Accuracy Trade-off:** `all-MiniLM` is 5x smaller and faster, with only a minor drop in retrieval quality for general English text.
- **Storage:** 384 dimensions require significantly less RAM and disk space than 1024 dimensions.

### Q: Explain the "Hybrid Chunking" strategy used in this project.
**A:**
- **Semantic Splitting:** We first split by Markdown headers (`#`, `##`). This respects the author's logical structure (chapters, sections).
- **Fallback:** If a section is too large (e.g., > 1000 tokens), we apply a sliding window (token-based) split to ensure chunks fit in the context window.
- **Benefit:** Prevents cutting sentences in half or separating a header from its content.

### Q: How does the "Checksum" logic improve the ingestion pipeline?
**A:**
- **Idempotency:** It ensures that running the ingestion script multiple times doesn't create duplicate data.
- **Efficiency:** We calculate the SHA256 hash of the file content. If the hash matches an existing record in the DB, we skip processing (OCR, chunking, embedding), saving massive compute time.

### Q: What is "Streaming" in the context of LLMs, and why is it important for UX?
**A:**
- **Definition:** The server sends the response chunk-by-chunk as it's generated, rather than waiting for the full completion.
- **UX Benefit:** Reduces "Time to First Token" (TTFT). The user sees activity immediately, making the system feel faster, even if the total generation time is the same.

### Q: Should we use RabbitMQ for queuing requests?
**A:**
- **Use Case:** RabbitMQ is excellent for decoupling heavy background tasks (like ingesting a 500-page PDF) from the web server. It prevents the user's browser from timing out while waiting for processing.
- **Trade-off:** For a project of this size, it adds significant operational complexity (another service to manage).
- **Alternative:** Since we are already planning to use **Redis** for caching (Phase 8), we can use Redis as a lightweight message broker (with Celery or ARQ) to achieve the same queuing benefits without the overhead of RabbitMQ.

### Q: What is an HNSW Index and why do we need it?
**A:**
- **Definition:** Hierarchical Navigable Small World. It's a graph-based algorithm for approximate nearest neighbor search.
- **Benefit:** Without an index, the database performs a "sequential scan" (checking every single vector), which is O(N). With HNSW, search becomes O(log N), making it scalable to millions of chunks.


1. **Architecture:**  
*Q: Explain the architecture of your RAG system and why you made those design choices.*  
*A:* “The pipeline has four main components: document ingestion using Docling for multi-format parsing, chunking & embeddings via SentenceTransformers, storage in PostgreSQL with pgvector for vector search, and an LLM interface abstracted for Gemini integration. I prioritized modularity so we can swap models/databases easily, and implemented checksum-based ingestion to avoid redundant processing.”

2. **Scalability:**  
*Q: How would you scale your RAG system to handle hundreds of thousands of documents?*  
*A:* “I’d decouple ingestion into a batch processing job, possibly distributed via a queue like RabbitMQ. For embeddings, I’d use hardware acceleration and persist them in a cloud-native vector database (e.g., Pinecone) or scale Postgres with partitioning and dedicated read replicas. For querying, I might pre-compute retrieval caches and use streaming responses to the UI.”

3. **Data Freshness & Re-ingestion:**  
*Q: How do you handle updates to source documents?*  
*A:* “Each document has a checksum. On ingestion we compare checksums to detect modifications. When a change is detected we delete existing chunks and re-ingest. This ensures retriever results are always up to date.”

4. **Latency Considerations:**  
*Q: How do you keep query latency low?*  
*A:* “I cache embeddings, ensure vector indexes are properly configured (e.g., IVFFlat with tuned parameters), and batch DB calls. At the LLM layer I might use prompt templates optimized for brevity and, where possible, implement response streaming.”

5. **Prompt Engineering:**  
*Q: How do you construct prompts for retrieved context?*  
*A:* “I use a structured template: instructions + query + a ‘context’ section containing the top-k chunks labeled with sources. I include guardrails like ‘Use only the provided context’. For longer contexts I summarize per chunk to stay under token limits.”

6. **Evaluation:**  
*Q: How do you evaluate the effectiveness of your RAG pipeline?*  
*A:* “By combining automated metrics—like retrieval precision@k using labeled QA pairs—and human qualitative assessment. I also log relevance feedback to refine chunking and embeddings.”

7. **Security & Privacy:**  
*Q: How do you manage sensitive documents?*  
*A:* “Encrypt at rest (Postgres + disk), use secure connections for embeddings/LLM. Include role-based access control and audit logs. If using external APIs, avoid sending sensitive data or mask it first.”

8. **Tool Selection:**  
*Q: Why did you choose PostgreSQL with pgvector over FAISS or Pinecone?*  
*A:* “Postgres with pgvector keeps relational metadata and vector search in one place, simplifies deployment, and is cost-effective. For moderate scale, it performs well. We can migrate to specialized vector DBs later if needed.”