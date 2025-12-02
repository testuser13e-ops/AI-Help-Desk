"""
Script to ingest KB documents into vector store (PostgreSQL with pgvector)
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.kb_loader import KBLoader
from app.services.vector_store import VectorStore
from app.services.embedding_service import EmbeddingService
from app.core.database import SessionLocal
from app.models.database import Base
from sqlalchemy import text


async def ingest_kb():
    """Load KB documents, generate embeddings, and add to PostgreSQL vector store"""
    print("Loading KB documents...")
    loader = KBLoader()
    documents = loader.load_all_documents()
    
    if len(documents) == 0:
        print("WARNING: No KB documents found. The application will work but RAG features may be limited.")
        print("Make sure KB files are available in the kb/ directory or mounted volume.")
        return
    
    print(f"Found {len(documents)} KB documents")
    
    # Initialize services
    embedding_service = EmbeddingService()
    db = SessionLocal()
    
    try:
        # Ensure pgvector extension is enabled
        print("Ensuring pgvector extension is enabled...")
        vector_store = VectorStore(db=db)
        await vector_store.ensure_pgvector_extension(db=db)
        
        # Create tables if they don't exist
        print("Creating database tables...")
        Base.metadata.create_all(bind=db.bind)
        db.commit()
        
        # Process each document
        all_chunks = []
        for doc in documents:
            print(f"Processing: {doc['title']} ({doc['id']})")
            chunks = loader.chunk_document(doc)
            print(f"  Created {len(chunks)} chunks")
            
            # Generate embeddings for each chunk
            chunk_texts = [chunk['content'] for chunk in chunks]
            print(f"  Generating embeddings...")
            embeddings = await embedding_service.generate_embeddings_batch(chunk_texts)
            
            # Format chunks for vector store with embeddings
            for i, chunk in enumerate(chunks):
                all_chunks.append({
                    "id": chunk['id'],
                    "title": chunk['title'],
                    "content": chunk['content'],
                    "embedding": embeddings[i],
                    "metadata": {
                        **chunk['metadata'],
                        "title": chunk['title']
                    }
                })
        
        print(f"\nAdding {len(all_chunks)} chunks to vector store...")
        await vector_store.add_documents(all_chunks, db=db)
        db.commit()
        
        print("KB ingestion complete!")
        print(f"Total chunks stored: {len(all_chunks)}")
        
    except Exception as e:
        print(f"Error during ingestion: {str(e)}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(ingest_kb())

