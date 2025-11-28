"""
Embedding service - generates embeddings for text
Uses provider abstraction to support OpenAI or local models
"""
from typing import List
from app.services.embedding_providers.factory import get_embedding_provider


class EmbeddingService:
    """Service for generating text embeddings"""
    
    def __init__(self):
        # Use provider factory to get appropriate embedding provider
        # This allows easy swapping between OpenAI and local models
        self.provider = get_embedding_provider()
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text
        
        Returns a list of floats representing the embedding vector
        """
        try:
            return await self.provider.generate_embedding(text)
        except Exception as e:
            raise Exception(f"Error generating embedding: {str(e)}")
    
    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batch
        
        Returns a list of embedding vectors
        """
        try:
            return await self.provider.generate_embeddings_batch(texts)
        except Exception as e:
            raise Exception(f"Error generating embeddings: {str(e)}")

