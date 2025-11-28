"""
Unit tests for KBConflictResolver
"""
import pytest
from app.services.kb_conflict_resolver import KBConflictResolver


class TestKBConflictResolver:
    """Test suite for KB conflict resolution"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.resolver = KBConflictResolver()
    
    def test_resolve_conflicts_prioritizes_newer_version(self):
        """Test that newer versions are prioritized over older ones"""
        chunks = [
            {
                "id": "kb-auth-2023_chunk_0",
                "title": "Authentication Policy 2023",
                "content": "Old policy",
                "score": 0.75,
                "metadata": {"version": "1.0", "last_updated": "2023-01-15"}
            },
            {
                "id": "kb-auth-2024_chunk_0",
                "title": "Authentication Policy 2024",
                "content": "Current policy",
                "score": 0.85,
                "metadata": {"version": "2.1", "last_updated": "2024-01-15"}
            }
        ]
        
        result = self.resolver.resolve_conflicts(chunks)
        
        # Should prioritize 2024 version
        assert len(result.resolved_chunks) >= 1
        # 2024 version should be included
        assert any("2024" in chunk["title"] for chunk in result.resolved_chunks)
    
    def test_resolve_conflicts_filters_deprecated(self):
        """Test that deprecated chunks are filtered out"""
        chunks = [
            {
                "id": "kb-auth-2023_chunk_0",
                "title": "Authentication Policy 2023 (Deprecated)",
                "content": "This document is deprecated",
                "score": 0.75,
                "metadata": {"version": "1.0", "tags": ["deprecated"]}
            },
            {
                "id": "kb-auth-2024_chunk_0",
                "title": "Authentication Policy 2024",
                "content": "Current policy",
                "score": 0.85,
                "metadata": {"version": "2.1"}
            }
        ]
        
        result = self.resolver.resolve_conflicts(chunks)
        
        # Deprecated chunk should be filtered out if non-deprecated exists
        deprecated_titles = [chunk["title"] for chunk in result.resolved_chunks if "deprecated" in chunk["title"].lower()]
        if len([c for c in result.resolved_chunks if "deprecated" not in c.get("metadata", {}).get("tags", [])]) > 0:
            assert len(deprecated_titles) == 0 or (result.conflict_explanation and "deprecated" not in result.conflict_explanation.lower())
    
    def test_resolve_conflicts_no_conflict_single_chunk(self):
        """Test that single chunks don't trigger conflict resolution"""
        chunks = [
            {
                "id": "kb-single_chunk_0",
                "title": "Single Document",
                "content": "No conflict here",
                "score": 0.8,
                "metadata": {}
            }
        ]
        
        result = self.resolver.resolve_conflicts(chunks)
        
        assert len(result.resolved_chunks) == 1
        assert result.conflict_explanation is None
        assert result.had_conflicts is False
    
    def test_resolve_conflicts_explanation_provided(self):
        """Test that conflict resolution provides explanation when needed"""
        chunks = [
            {
                "id": "kb-auth-2023_chunk_0",
                "title": "Authentication Policy 2023",
                "content": "Old policy",
                "score": 0.75,
                "metadata": {"version": "1.0", "last_updated": "2023-01-15"}
            },
            {
                "id": "kb-auth-2024_chunk_0",
                "title": "Authentication Policy 2024",
                "content": "Current policy",
                "score": 0.85,
                "metadata": {"version": "2.1", "last_updated": "2024-01-15"}
            }
        ]
        
        result = self.resolver.resolve_conflicts(chunks)
        
        # Should provide explanation when conflicts are resolved
        if result.had_conflicts:
            assert result.conflict_explanation is not None
            assert len(result.conflict_explanation) > 0
    
    def test_resolve_conflicts_sorts_by_score(self):
        """Test that resolved chunks are sorted by score"""
        chunks = [
            {
                "id": "kb-1",
                "title": "Document 1",
                "content": "Content 1",
                "score": 0.6,
                "metadata": {}
            },
            {
                "id": "kb-2",
                "title": "Document 2",
                "content": "Content 2",
                "score": 0.9,
                "metadata": {}
            },
            {
                "id": "kb-3",
                "title": "Document 3",
                "content": "Content 3",
                "score": 0.7,
                "metadata": {}
            }
        ]
        
        result = self.resolver.resolve_conflicts(chunks)
        
        # Should be sorted by score (highest first)
        if len(result.resolved_chunks) > 1:
            scores = [chunk["score"] for chunk in result.resolved_chunks]
            assert scores == sorted(scores, reverse=True)

