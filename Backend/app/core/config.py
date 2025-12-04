"""
Application configuration using Pydantic settings
"""
from pydantic_settings import BaseSettings
from pydantic import field_validator, ConfigDict
from typing import List, Union


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/helpdesk_db"
    
    # Provider Selection (local, template)
    LLM_PROVIDER: str = "template"  # template = no LLM, local = Ollama
    
    # Local LLM Configuration (for Ollama, etc.)
    LOCAL_LLM_ENABLED: bool = False
    LOCAL_LLM_URL: str = "http://localhost:11434"  # Ollama default
    LLM_MODEL: str = "llama2"  # Model name for Ollama
    
    # Local Embedding Configuration (sentence-transformers)
    LOCAL_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"  # 384 dimensions
    
   
    OPENAI_API_KEY: str = ""  
    EMBEDDING_PROVIDER: str = "local"  
    EMBEDDING_MODEL: str = ""  
    # Application
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    ENVIRONMENT: str = "development"
    # CORS Origins - can be set via .env file or environment variable
    # Format: comma-separated list of origins (e.g., "https://example.com,http://localhost:5173")
    # Note: Trailing slashes are automatically removed for proper CORS matching
    CORS_ORIGINS: Union[str, List[str]] = "https://ai-help-desk-xi.vercel.app,http://localhost:5173,http://localhost:3000,http://localhost:5174"
    
    @field_validator('CORS_ORIGINS', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS_ORIGINS from string or list, normalize URLs by removing trailing slashes"""
        if isinstance(v, str):
            # Split comma-separated string, strip whitespace, and remove trailing slashes
            origins = []
            for origin in v.split(','):
                origin = origin.strip()
                if origin:
                    # Remove trailing slash for proper CORS matching
                    # CORS treats "https://example.com" and "https://example.com/" as different origins
                    origin = origin.rstrip('/')
                    origins.append(origin)
            return origins
        elif isinstance(v, list):
            # Handle list input, normalize each item
            normalized = []
            for origin in v:
                if isinstance(origin, str):
                    origin = origin.strip().rstrip('/')
                    if origin:
                        normalized.append(origin)
                else:
                    normalized.append(origin)
            return normalized
        return v
    
    # Vector Store (using PostgreSQL pgvector)
    VECTOR_STORE_TYPE: str = "postgresql_pgvector"
    
    # Security
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # Determinism Settings
    LLM_TEMPERATURE: float = 0.0  # Zero temperature for full determinism
    ENABLE_DETERMINISTIC_CACHE: bool = True  # Enable deterministic caching
    
    # Offline Mode (for air-gapped environments)
    OFFLINE_MODE: bool = False  # Set to True for air-gapped deployments
    KB_ONLY_MODE: bool = False  # Fallback to KB-only if LLM unavailable
    
    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )  


settings = Settings()

