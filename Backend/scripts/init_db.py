"""
Script to initialize database and run migrations
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import engine, Base
from app.models.database import Conversation, Message, Ticket, Metric, KBDocument
from sqlalchemy import text


def init_db():
    """Create all database tables and enable pgvector extension"""
    print("Enabling pgvector extension...")
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()
    
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    
    # Create HNSW index for vector search (if not exists)
    print("Creating vector search index...")
    try:
        with engine.connect() as conn:
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_kb_documents_embedding 
                ON kb_documents 
                USING hnsw (embedding vector_cosine_ops)
            """))
            conn.commit()
    except Exception as e:
        print(f"Note: Index may already exist: {str(e)}")
    
    print("Database tables created successfully!")


if __name__ == "__main__":
    init_db()

