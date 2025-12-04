"""
Tests for Error Handling Service
"""
import pytest
from app.services.error_handling_service import ErrorHandlingService, FallbackMode


def test_handle_llm_error():
    """Test LLM error handling"""
    service = ErrorHandlingService()
    
    error = Exception("LLM service unavailable")
    context = {"kb_references": []}
    
    result = service.handle_llm_error(error, context)
    
    assert "answer" in result
    assert result["fallback_mode"] == "kb_only" or result["fallback_mode"] == "degraded"
    assert "error" in result


def test_handle_vector_db_error():
    """Test vector DB error handling"""
    service = ErrorHandlingService()
    
    error = Exception("Database connection failed")
    context = {}
    
    result = service.handle_vector_db_error(error, context)
    
    assert "answer" in result
    assert result["fallback_mode"] == "degraded"
    assert "error" in result


def test_handle_embedding_error():
    """Test embedding error handling"""
    service = ErrorHandlingService()
    
    error = Exception("Embedding service unavailable")
    context = {}
    
    result = service.handle_embedding_error(error, context)
    
    assert "answer" in result
    assert result["fallback_mode"] == "degraded"


def test_set_offline_mode():
    """Test offline mode setting"""
    service = ErrorHandlingService()
    
    assert service.is_offline_mode() is False
    
    service.set_offline_mode(True)
    assert service.is_offline_mode() is True
    
    service.set_offline_mode(False)
    assert service.is_offline_mode() is False


def test_get_fallback_response_kb_only():
    """Test KB-only fallback response"""
    service = ErrorHandlingService()
    
    kb_content = "Step 1: Check credentials\nStep 2: Verify access"
    result = service.get_fallback_response(FallbackMode.KB_ONLY, kb_content)
    
    assert "answer" in result
    assert "KB-only" in result["answer"] or "KB" in result["answer"]
    assert result["fallback_mode"] == "kb_only"


def test_get_fallback_response_offline():
    """Test offline fallback response"""
    service = ErrorHandlingService()
    
    result = service.get_fallback_response(FallbackMode.OFFLINE)
    
    assert "answer" in result
    assert "offline" in result["answer"].lower()
    assert result["fallback_mode"] == "offline"


def test_reset_error_counts():
    """Test error count reset"""
    service = ErrorHandlingService()
    
    # Trigger some errors
    service.handle_llm_error(Exception("test"), {})
    service.handle_llm_error(Exception("test"), {})
    
    assert len(service.error_counts) > 0
    
    service.reset_error_counts()
    
    assert len(service.error_counts) == 0
    assert service.current_mode == FallbackMode.NORMAL

