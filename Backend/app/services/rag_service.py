"""
RAG service - handles knowledge base retrieval
"""
from typing import List, Dict, Optional, Tuple
from app.services.vector_store import VectorStore
from app.services.kb_loader import KBLoader
from app.services.kb_conflict_resolver import KBConflictResolver, ConflictResolutionResult
from app.services.role_service import RoleService
from app.services.error_handling_service import ErrorHandlingService


class RAGService:
    """Service for Retrieval-Augmented Generation"""
    
    def __init__(self):
        self.vector_store = VectorStore()
        self.kb_loader = KBLoader()
        self.conflict_resolver = KBConflictResolver()
        self.role_service = RoleService()
        self.error_handler = ErrorHandlingService()
    
    async def retrieve(
        self,
        query: str,
        context: Dict,
        limit: int = 5,
        user_role: Optional[str] = None
    ) -> List[Dict]:
        """
        Retrieve relevant KB chunks for a query
        
        Returns list of KB chunks with metadata
        """
        try:
            # CRITICAL: If user explicitly asks about conflicts, retrieve more chunks
            # to ensure we get both versions of conflicting documents
            query_lower = query.lower()
            user_asked_about_conflicts = any(phrase in query_lower for phrase in [
                "different things", "which is right", "which is correct", "conflicting",
                "conflict", "disagree", "contradict", "say different", "two kb docs", "two docs"
            ])
            
            # Use vector store to find similar chunks (get more than needed for conflict resolution and chunk combination)
            # Get more chunks to ensure we can combine split sections
            # If user asked about conflicts, get even more to find both versions
            search_limit = limit * 5 if user_asked_about_conflicts else limit * 3
            results = await self.vector_store.search(query, limit=search_limit)
            
            # Format results with KB metadata
            kb_chunks = []
            for result in results:
                kb_chunks.append({
                    "id": result.get("id"),
                    "title": result.get("title"),
                    "content": result.get("content"),
                    "score": result.get("score"),
                    "metadata": result.get("metadata", {})
                })
            
            # Resolve conflicts between chunks
            resolution_result = self.conflict_resolver.resolve_conflicts(kb_chunks)
            
            # Limit to requested number after resolution
            resolved_chunks = resolution_result.resolved_chunks[:limit]
            
            # Filter KB chunks based on role permissions
            if user_role:
                resolved_chunks = self.role_service.filter_kb_chunks_by_role(user_role, resolved_chunks)
            
            # Add conflict explanation to first chunk if conflicts were resolved
            if resolution_result.had_conflicts and resolution_result.conflict_explanation:
                if resolved_chunks:
                    resolved_chunks[0]["conflict_explanation"] = resolution_result.conflict_explanation
            
            return resolved_chunks
        except Exception as e:
            # Handle vector DB or embedding errors gracefully
            # Log error internally but don't expose details
            self.error_handler.handle_vector_db_error(e, {"query": query})
            # Return empty results (caller should handle gracefully)
            return []
        
        # Format results with KB metadata
        kb_chunks = []
        for result in results:
            kb_chunks.append({
                "id": result.get("id"),
                "title": result.get("title"),
                "content": result.get("content"),
                "score": result.get("score"),
                "metadata": result.get("metadata", {})
            })
        
        # Resolve conflicts between chunks
        resolution_result = self.conflict_resolver.resolve_conflicts(kb_chunks)
        
        # Limit to requested number after resolution
        resolved_chunks = resolution_result.resolved_chunks[:limit]
        
        # Filter KB chunks based on role permissions
        if user_role:
            resolved_chunks = self.role_service.filter_kb_chunks_by_role(user_role, resolved_chunks)
        
        # Add conflict explanation to first chunk if conflicts were resolved
        if resolution_result.had_conflicts and resolution_result.conflict_explanation:
            if resolved_chunks:
                resolved_chunks[0]["conflict_explanation"] = resolution_result.conflict_explanation
        
        return resolved_chunks
    
    async def retrieve_with_conflict_info(
        self,
        query: str,
        context: Dict,
        limit: int = 5
    ) -> Tuple[List[Dict], Optional[str]]:
        """
        Retrieve KB chunks and return conflict resolution info
        
        Returns (kb_chunks, conflict_explanation)
        """
        # Use vector store to find similar chunks
        results = await self.vector_store.search(query, limit=limit * 2)
        
        # Format results with KB metadata
        kb_chunks = []
        for result in results:
            kb_chunks.append({
                "id": result.get("id"),
                "title": result.get("title"),
                "content": result.get("content"),
                "score": result.get("score"),
                "metadata": result.get("metadata", {})
            })
        
        # Resolve conflicts
        resolution_result = self.conflict_resolver.resolve_conflicts(kb_chunks)
        
        # Limit to requested number
        resolved_chunks = resolution_result.resolved_chunks[:limit]
        
        return (resolved_chunks, resolution_result.conflict_explanation if resolution_result.had_conflicts else None)

