"""
Embedding Provider Factory
"""
from app.core.config import settings
from app.services.embedding_providers.local_provider import LocalEmbeddingProvider
from app.services.embedding_providers.base import BaseEmbeddingProvider


def get_embedding_provider() -> BaseEmbeddingProvider:
    """
    Factory function to get the embedding provider
    
    Returns LocalEmbeddingProvider using sentence-transformers
    """
    model_name = getattr(settings, 'LOCAL_EMBEDDING_MODEL', 'all-MiniLM-L6-v2')
    return LocalEmbeddingProvider(model_name=model_name)

