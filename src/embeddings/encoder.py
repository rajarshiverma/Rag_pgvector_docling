from typing import List
from sentence_transformers import SentenceTransformer
from src.config import EMBEDDING_MODEL

class EmbeddingModel:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmbeddingModel, cls).__new__(cls)
            print(f"Loading embedding model: {EMBEDDING_MODEL}...")
            cls._instance.model = SentenceTransformer(EMBEDDING_MODEL)
            print("✅ Model loaded.")
        return cls._instance

    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generates embeddings for a batch of texts.
        Returns a list of vectors (lists of floats).
        """
        if not texts:
            return []
        
        # normalize_embeddings=True is usually good for cosine similarity
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()
