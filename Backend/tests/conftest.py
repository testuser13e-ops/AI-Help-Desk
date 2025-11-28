"""
Pytest configuration and shared fixtures
"""
import pytest
from unittest.mock import Mock, AsyncMock, MagicMock
from typing import Dict, List
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def mock_db_session():
    """Mock database session"""
    session = MagicMock()
    session.query = MagicMock()
    session.add = MagicMock()
    session.commit = MagicMock()
    session.refresh = MagicMock()
    session.execute = MagicMock()
    return session


@pytest.fixture
def mock_kb_chunks():
    """Sample KB chunks for testing"""
    return [
        {
            "id": "kb-auth-policy-2024_chunk_0",
            "title": "Authentication and MFA Policy – 2024",
            "content": "In 2024, CyberLab requires multi-factor authentication (MFA) for all users. To reset your MFA device, contact support.",
            "score": 0.85,
            "metadata": {
                "version": "2.1",
                "last_updated": "2024-01-15",
                "tags": ["authentication", "mfa", "security"]
            }
        },
        {
            "id": "kb-auth-policy-2023_chunk_0",
            "title": "Authentication and MFA Policy – 2023",
            "content": "In 2023, CyberLab required MFA. This document is deprecated.",
            "score": 0.75,
            "metadata": {
                "version": "1.0",
                "last_updated": "2023-01-15",
                "tags": ["authentication", "deprecated"]
            }
        },
        {
            "id": "kb-vm-recovery_chunk_0",
            "title": "Virtual Lab Operations and Recovery",
            "content": "If your VM crashes, you can recover your work from the last checkpoint. Contact support if recovery fails.",
            "score": 0.90,
            "metadata": {
                "version": "1.0",
                "last_updated": "2024-03-01",
                "tags": ["vm", "recovery"]
            }
        }
    ]


@pytest.fixture
def mock_vector_store():
    """Mock vector store"""
    store = AsyncMock()
    store.search = AsyncMock(return_value=[])
    store.add_documents = AsyncMock()
    return store


@pytest.fixture
def mock_embedding_service():
    """Mock embedding service"""
    service = AsyncMock()
    service.generate_embedding = AsyncMock(return_value=[0.1] * 384)
    service.generate_embeddings_batch = AsyncMock(return_value=[[0.1] * 384])
    return service


@pytest.fixture
def mock_llm_service():
    """Mock LLM service"""
    service = AsyncMock()
    service.generate_response = AsyncMock(return_value={
        "answer": "Based on the knowledge base, here's the solution...",
        "confidence": 0.85,
        "kb_references": [
            {"id": "kb-auth-policy-2024_chunk_0", "title": "Authentication Policy 2024"}
        ],
        "conflict_explanation": None
    })
    return service


@pytest.fixture
def sample_chat_request():
    """Sample chat request"""
    return {
        "sessionId": "test_session_123",
        "message": "I can't log in",
        "userRole": "trainee",
        "context": {}
    }


@pytest.fixture
def sample_context():
    """Sample conversation context"""
    return {
        "session_id": "test_session_123",
        "user_role": "trainee",
        "environment": None,
        "browser": None,
        "os": None
    }

