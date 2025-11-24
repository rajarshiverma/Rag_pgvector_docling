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