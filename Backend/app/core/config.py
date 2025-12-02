"""
Application configuration using Pydantic settings
"""
from pydantic_settings import BaseSettings
from pydantic import field_validator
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
    CORS_ORIGINS: Union[str, List[str]] = "https://ai-help-desk-xi.vercel.app,http://localhost:5173,http://localhost:3000"
    
    @field_validator('CORS_ORIGINS', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS_ORIGINS from string or list"""
        if isinstance(v, str):
            # Split comma-separated string and strip whitespace
            return [origin.strip() for origin in v.split(',') if origin.strip()]
        return v
    
    # Vector Store (using PostgreSQL pgvector)
    VECTOR_STORE_TYPE: str = "postgresql_pgvector"
    
    # Security
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  


settings = Settings()

