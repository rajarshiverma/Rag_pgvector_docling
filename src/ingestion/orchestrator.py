import os
from src.ingestion.checksum import calculate_file_checksum
from src.db.ops import check_document_exists, register_document, insert_chunks
from src.ingestion.loader import load_document
from src.ingestion.chunker import chunk_document
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

def ingest_directory(source_dir: str):
    """
    Scans a directory for PDF/DOCX files and registers them if they are new or modified.
    """
    print(f"📂 Scanning directory: {source_dir}")
    logger.info(f"Starting ingestion for directory: {source_dir}")
    
    if not os.path.exists(source_dir):
        print(f"❌ Directory not found: {source_dir}")
        return

    supported_extensions = ('.pdf', '.docx')
    
    for root, _, files in os.walk(source_dir):
        for file in files:
            if file.lower().endswith(supported_extensions):
                file_path = os.path.join(root, file)
                try:
                    checksum = calculate_file_checksum(file_path)
                    
                    if check_document_exists(file, checksum):
                        print(f"⏭️  Skipping (already ingested): {file}")
                    else:
                        doc_id = register_document(file, file_path, checksum)
                        print(f"✅ Registered document: {file} (ID: {doc_id})")
                        logger.info(f"Registered document: {file} (ID: {doc_id})")
                        
                        # Phase 3: Load and Chunk
                        print(f"   📄 Loading and chunking...")
                        
                        doc = load_document(file_path)
                        chunks = chunk_document(doc)
                        
                        # Phase 4: Generate Embeddings
                        if chunks:
                            print(f"   🧠 Generating embeddings for {len(chunks)} chunks...")
                            from src.embeddings.encoder import EmbeddingModel
                            encoder = EmbeddingModel()
                            
                            texts = [c['content'] for c in chunks]
                            embeddings = encoder.encode_batch(texts)
                            
                            for i, chunk in enumerate(chunks):
                                chunk['embedding'] = embeddings[i]
                        
                        insert_chunks(doc_id, chunks)
                        print(f"   🧩 Inserted {len(chunks)} chunks with embeddings.")
                        logger.info(f"Inserted {len(chunks)} chunks for document {file}")
                        
                except Exception as e:
                    print(f"❌ Error processing {file}: {e}")

async def ingest_directory_background(directory_path: str):
    """
    Enqueues ingestion task to ARQ (Redis).
    """
    try:
        from arq import create_pool
        from arq.connections import RedisSettings
        
        redis = await create_pool(RedisSettings())
        await redis.enqueue_job('task_ingest_directory', directory_path)
        print(f"🚀 Ingestion for '{directory_path}' queued in background worker.")
        await redis.close()
    except ImportError:
        logger.error("ARQ not installed. Cannot run background task.")
    except Exception as e:
        logger.error(f"Failed to enqueue background task: {e}")
