from typing import List, Dict
from src.embeddings.encoder import EmbeddingModel
from src.db.ops import search_chunks
from src.utils.logger import setup_logger
from functools import lru_cache

logger = setup_logger(__name__)

@lru_cache(maxsize=100)
def retrieve_similar_chunks(query: str, limit: int = 5) -> List[Dict]:
    """
    Retrieves the most similar chunks for a given query.
    """
    # 1. Generate embedding for the query
    encoder = EmbeddingModel()
    # encode_batch expects a list, so we wrap the single query
    query_embedding = encoder.encode_batch([query])[0]
    
    # 2. Search in DB
    results = search_chunks(query_embedding, limit)
    logger.info(f"Query: '{query}' returned {len(results)} results")
    
    # 3. Format results (optional, but good for consistency)
    formatted_results = []
    for row in results:
        formatted_results.append({
            "content": row['content'],
            "metadata": row['metadata'],
            "score": row['score']
        })
        
    return formatted_results
