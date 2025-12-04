"""
Tests for KB version override logic
"""
import pytest
from app.services.kb_conflict_resolver import KBConflictResolver, ConflictResolutionResult


def test_newer_version_overrides_older():
    """Test that newer KB versions override older versions"""
    resolver = KBConflictResolver()
    
    chunks = [
        {
            "id": "kb-auth-policy-2023_chunk_0",
            "title": "Authentication Policy 2023",
            "content": "Old policy content",
            "score": 0.8,
            "metadata": {
                "version": "2023",
                "last_updated": "2023-01-01",
                "parent_id": "kb-auth-policy"
            }
        },
        {
            "id": "kb-auth-policy-2024_chunk_0",
            "title": "Authentication Policy 2024",
            "content": "New policy content",
            "score": 0.7,
            "metadata": {
                "version": "2024",
                "last_updated": "2024-01-01",
                "parent_id": "kb-auth-policy"
            }
        }
    ]
    
    result = resolver.resolve_conflicts(chunks)
    
    # Should pick 2024 version even though it has lower score
    assert len(result.resolved_chunks) > 0
    authoritative = result.resolved_chunks[0]
    assert "2024" in authoritative.get("title", "") or "2024" in authoritative.get("id", "")
    
    # Should have conflict explanation
    if result.had_conflicts:
        assert result.conflict_explanation is not None


def test_deprecated_chunks_filtered():
    """Test that deprecated chunks are filtered out when non-deprecated exist"""
    resolver = KBConflictResolver()
    
    chunks = [
        {
            "id": "kb-auth-policy-2023_chunk_0",
            "title": "Authentication Policy 2023 (Deprecated)",
            "content": "This is deprecated. Old policy content.",
            "score": 0.9,
            "metadata": {
                "version": "2023",
                "last_updated": "2023-01-01",
                "tags": ["deprecated"]
            }
        },
        {
            "id": "kb-auth-policy-2024_chunk_0",
            "title": "Authentication Policy 2024",
            "content": "New policy content",
            "score": 0.8,
            "metadata": {
                "version": "2024",
                "last_updated": "2024-01-01"
            }
        }
    ]
    
    result = resolver.resolve_conflicts(chunks)
    
    # Should pick 2024 (non-deprecated) even though 2023 has higher score
    authoritative = result.resolved_chunks[0]
    assert "deprecated" not in authoritative.get("title", "").lower()
    assert "2024" in authoritative.get("title", "") or "2024" in authoritative.get("id", "")


def test_version_parsing():
    """Test version string parsing"""
    resolver = KBConflictResolver()
    
    # Test numeric versions
    assert resolver._parse_version("2.1") == 2.1
    assert resolver._parse_version("1.0") == 1.0
    assert resolver._parse_version("v2.1") == 2.1
    
    # Test year-based versions
    assert resolver._parse_version("2024") == 2024.0
    assert resolver._parse_version("2023") == 2023.0
    
    # Test invalid versions (should default to 1.0)
    assert resolver._parse_version("invalid") == 1.0
    assert resolver._parse_version("") == 1.0


def test_year_extraction_from_title():
    """Test year extraction from document titles"""
    resolver = KBConflictResolver()
    
    assert resolver._extract_year_from_title("Authentication Policy 2024") == 2024
    assert resolver._extract_year_from_title("Policy 2023") == 2023
    assert resolver._extract_year_from_title("No year here") is None


def test_last_updated_priority():
    """Test that last_updated date is used for prioritization"""
    resolver = KBConflictResolver()
    
    # Use chunks with same parent_id so they'll be grouped together
    chunks = [
        {
            "id": "kb-doc-1",
            "title": "Authentication Policy",
            "content": "Content 1",
            "score": 0.8,
            "metadata": {
                "version": "1.0",
                "last_updated": "2024-01-01",
                "parent_id": "kb-auth-policy"
            }
        },
        {
            "id": "kb-doc-2",
            "title": "Authentication Policy",
            "content": "Content 2",
            "score": 0.8,
            "metadata": {
                "version": "1.0",
                "last_updated": "2024-06-01",  # Newer date
                "parent_id": "kb-auth-policy"
            }
        }
    ]
    
    result = resolver.resolve_conflicts(chunks)
    
    # Should pick document with newer last_updated date
    authoritative = result.resolved_chunks[0]
    assert authoritative.get("metadata", {}).get("last_updated") == "2024-06-01"

