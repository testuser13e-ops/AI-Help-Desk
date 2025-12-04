"""
Local Embedding Provider (sentence-transformers)
"""
from typing import List
from app.services.embedding_providers.base import BaseEmbeddingProvider

try:
    from sentence_transformers import SentenceTransformer
except ImportError as e:
    raise ImportError(
        "sentence-transformers is required for LocalEmbeddingProvider. "
        "Install with: pip install sentence-transformers"
    ) from e


class LocalEmbeddingProvider(BaseEmbeddingProvider):
    """Local embedding implementation using sentence-transformers"""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize local embedding model
        
        Options:
        - all-MiniLM-L6-v2: 384 dimensions (fast, good quality)
        - BAAI/bge-small-en-v1.5: 384 dimensions (better quality)
        - sentence-transformers/all-mpnet-base-v2: 768 dimensions (best quality, slower)
        """
        self.model = SentenceTransformer(model_name)
        self.dimension = self.model.get_sentence_embedding_dimension()
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding using local model"""
        # sentence-transformers is synchronous, but we keep async interface
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding.tolist()
    
    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings in batch using local model"""
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()

