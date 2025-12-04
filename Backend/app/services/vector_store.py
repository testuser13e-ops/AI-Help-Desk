"""
Vector store service - handles embeddings and similarity search using PostgreSQL with pgvector
"""
from typing import List, Dict, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, text, cast
from pgvector.sqlalchemy import Vector
import numpy as np
from app.core.database import get_db
from app.models.database import KBDocument
from app.services.embedding_service import EmbeddingService
from app.services.error_handling_service import ErrorHandlingService
from contextlib import contextmanager
import uuid
from datetime import date, datetime
import logging

logger = logging.getLogger(__name__)


def sanitize_metadata_for_json(metadata: Any) -> Any:
    """
    Recursively convert date/datetime objects to strings for JSON serialization
    """
    if isinstance(metadata, dict):
        return {k: sanitize_metadata_for_json(v) for k, v in metadata.items()}
    elif isinstance(metadata, list):
        return [sanitize_metadata_for_json(item) for item in metadata]
    elif isinstance(metadata, (date, datetime)):
        return metadata.isoformat()
    else:
        return metadata


class VectorStore:
    """Service for vector storage and similarity search using PostgreSQL pgvector"""
    
    def __init__(self, db: Session = None):
        self.embedding_service = EmbeddingService()
        self._db = db
        self.error_handler = ErrorHandlingService()
    
    @contextmanager
    def _get_db(self):
        """Get database session, either from dependency or create new"""
        if self._db:
            yield self._db
        else:
            db = next(get_db())
            try:
                yield db
            finally:
                db.close()
    
    async def search(self, query: str, limit: int = 5) -> List[Dict]:
        """
        Search for similar documents using vector similarity search
        
        Returns list of results with scores
        """
        try:
            # Generate embedding for query (may raise embedding error)
            try:
                query_embedding = await self.embedding_service.generate_embedding(query)
            except Exception as embed_error:
                # Handle embedding service errors
                logger.error(f"Embedding error: {str(embed_error)}")
                raise  # Re-raise to be caught by outer handler
            
            with self._get_db() as db:
                # Convert embedding to list (pgvector/psycopg2 needs list, not numpy array)
                if isinstance(query_embedding, np.ndarray):
                    embedding_list = query_embedding.tolist()
                else:
                    embedding_list = list(query_embedding)
                
                # Use raw SQL with proper vector casting to avoid numpy array issues
                # pgvector expects the vector to be passed as a string representation or cast properly
                embedding_dim = len(embedding_list)
                embedding_str = '[' + ','.join(map(str, embedding_list)) + ']'
                
                # Use text() with proper SQL for pgvector cosine distance
                query_sql = text(f"""
                    SELECT 
                        id,
                        doc_id,
                        title,
                        content,
                        metadata,
                        1 - (embedding <=> CAST(:embedding_vec AS vector)) AS similarity
                    FROM kb_documents
                    ORDER BY embedding <=> CAST(:embedding_vec AS vector)
                    LIMIT :limit_val
                """)
                
                results_rows = db.execute(
                    query_sql,
                    {
                        "embedding_vec": embedding_str,
                        "limit_val": limit
                    }
                ).fetchall()
                
                # Format results
                formatted_results = []
                for row in results_rows:
                    formatted_results.append({
                        "id": str(row.doc_id),
                        "content": row.content,
                        "score": float(row.similarity),
                        "metadata": row.metadata or {},
                        "title": row.title
                    })
                
                return formatted_results
                
                # Format results
                formatted_results = []
                for result in results:
                    formatted_results.append({
                        "id": str(result.doc_id),
                        "content": result.content,
                        "score": float(result.similarity),
                        "metadata": result.meta_data or {},
                        "title": result.title
                    })
                
                return formatted_results
                
        except Exception as e:
            # Handle vector DB or embedding errors gracefully
            logger.error(f"Vector search error: {str(e)}")
            # Return empty results (caller should handle gracefully)
            return []
    
    async def add_documents(self, documents: List[Dict], db: Optional[Session] = None):
        """
        Add documents to vector store
        
        documents: List of dicts with 'id', 'content', 'metadata', 'title', 'embedding'
        """
        try:
            use_external_db = db is not None
            
            if use_external_db:
                session = db
            else:
                session = next(get_db())
            
            try:
                for doc in documents:
                    # Check if document already exists
                    existing = session.query(KBDocument).filter(
                        KBDocument.doc_id == doc['id']
                    ).first()
                    
                    # Sanitize metadata to ensure JSON serialization
                    metadata = sanitize_metadata_for_json(doc.get('metadata', {}))
                    
                    if existing:
                        # Update existing document
                        existing.title = doc.get('title', existing.title)
                        existing.content = doc['content']
                        if doc.get('embedding'):
                            existing.embedding = np.array(doc['embedding'])
                        existing.meta_data = metadata
                        existing.updated_at = func.now()
                    else:
                        # Create new document
                        embedding = None
                        if doc.get('embedding'):
                            embedding = np.array(doc['embedding'])
                        
                        kb_doc = KBDocument(
                            id=uuid.uuid4(),
                            doc_id=doc['id'],
                            title=doc.get('title', ''),
                            content=doc['content'],
                            embedding=embedding,
                            meta_data=metadata,
                            chunk_index=metadata.get('chunk_index', 0),
                            parent_id=metadata.get('parent_id')
                        )
                        session.add(kb_doc)
                
                if not use_external_db:
                    session.commit()
                    
            finally:
                if not use_external_db:
                    session.close()
                    
        except Exception as e:
            raise Exception(f"Error adding documents to vector store: {str(e)}")
    
    async def get_all_chunks_from_document(self, doc_id_base: str) -> List[Dict]:
        """
        Get ALL chunks from a document by doc_id base (e.g., 'kb-access-authentication')
        Returns chunks sorted by chunk_index
        """
        try:
            with self._get_db() as db:
                # Query all chunks from the same document
                chunks = db.query(KBDocument).filter(
                    KBDocument.doc_id.like(f"{doc_id_base}%")
                ).order_by(KBDocument.chunk_index).all()
                
                formatted_results = []
                for chunk in chunks:
                    formatted_results.append({
                        "id": str(chunk.doc_id),
                        "content": chunk.content,
                        "score": 1.0,  # Not from similarity search, so default score
                        "metadata": chunk.meta_data or {},
                        "title": chunk.title
                    })
                
                return formatted_results
        except Exception as e:
            return []
    
    async def ensure_pgvector_extension(self, db: Optional[Session] = None):
        """
        Ensure pgvector extension is enabled in PostgreSQL
        """
        use_external_db = db is not None
        
        if use_external_db:
            session = db
        else:
            session = next(get_db())
        
        try:
            # Create extension if not exists
            session.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            if not use_external_db:
                session.commit()
        except Exception as e:
            pass
        finally:
            if not use_external_db:
                session.close()

