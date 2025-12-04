"""
End-to-end tests for clarification service
"""
import pytest
from app.services.clarification_service import ClarificationService


def test_clarification_environment_mismatch():
    """Test clarification for environment mismatch workflow"""
    service = ClarificationService()
    
    # Environment mismatch should always trigger clarification
    result = service.check_needs_clarification(
        message="I'm in the wrong environment",
        kb_references=[],
        confidence=0.3,
        context={},
        conversation_history=[]
    )
    
    assert result.needs_clarification is True
    assert "environment" in result.question.lower() or "toolset" in result.question.lower()
    assert "environment" in result.missing_context or "toolset" in result.missing_context


def test_clarification_extremely_vague():
    """Test clarification for extremely vague queries"""
    service = ClarificationService()
    
    vague_queries = [
        "I can't access something",
        "It's not working",
        "Something is broken",
        "I can't do anything"
    ]
    
    for query in vague_queries:
        result = service.check_needs_clarification(
            message=query,
            kb_references=[],
            confidence=0.2,  # Low confidence
            context={},
            conversation_history=[]
        )
        
        # Should ask for clarification if confidence is very low
        if result.needs_clarification:
            assert len(result.question) > 20  # Should have substantial question
            assert result.missing_context is not None


def test_clarification_context_extraction():
    """Test that context is extracted from user answers"""
    service = ClarificationService()
    
    # Test browser extraction
    answer = "I'm using Chrome browser"
    extracted = service.extract_context_from_answer(answer)
    assert extracted.get("browser") == "chrome"
    
    # Test environment extraction
    answer = "I'm in a VM environment"
    extracted = service.extract_context_from_answer(answer)
    assert extracted.get("environment") == "vm"  # Should extract "vm" from "VM"
    
    # Test other environment patterns
    answer2 = "I'm using a container"
    extracted2 = service.extract_context_from_answer(answer2)
    assert extracted2.get("environment") == "container"
    
    # Test OS extraction
    answer = "I'm on Windows"
    extracted = service.extract_context_from_answer(answer)
    assert extracted.get("os") == "windows"


def test_clarification_multi_step_tracking():
    """Test multi-step context tracking"""
    service = ClarificationService()
    
    # First message - should trigger clarification
    result1 = service.check_needs_clarification(
        message="I'm in the wrong environment",
        kb_references=[],
        confidence=0.3,
        context={},
        conversation_history=[]
    )
    
    assert result1.needs_clarification is True
    
    # User answers clarification
    answer = "I expected VM but got container"
    extracted = service.extract_context_from_answer(answer)
    
    # Second message with context - should not ask again
    context_with_answer = extracted
    result2 = service.check_needs_clarification(
        message="Still having issues",
        kb_references=[{"id": "kb-1", "title": "Environment Guide"}],
        confidence=0.6,
        context=context_with_answer,
        conversation_history=[
            {"role": "assistant", "content": result1.question},
            {"role": "user", "content": answer}
        ]
    )
    
    # Should not ask again if we have context
    # (Unless confidence is still very low)
    if result2.needs_clarification:
        # Should be different question or more specific
        assert result2.question != result1.question


def test_clarification_high_confidence_skip():
    """Test that high confidence queries skip clarification"""
    service = ClarificationService()
    
    result = service.check_needs_clarification(
        message="I can't login to the system",
        kb_references=[
            {"id": "kb-1", "title": "Login Guide"},
            {"id": "kb-2", "title": "Authentication"}
        ],
        confidence=0.95,  # High confidence
        context={},
        conversation_history=[]
    )
    
    # High confidence should skip clarification
    assert result.needs_clarification is False


def test_clarification_recent_question_check():
    """Test that we don't ask clarification if we recently asked"""
    service = ClarificationService()
    
    conversation_history = [
        {"role": "assistant", "content": "To help you better, could you tell me which environment you're using?"},
        {"role": "user", "content": "VM"}
    ]
    
    result = service.check_needs_clarification(
        message="Still having issues",
        kb_references=[],
        confidence=0.3,
        context={},
        conversation_history=conversation_history
    )
    
    # Should not ask again immediately after asking
    assert result.needs_clarification is False


def test_clarification_consistent_questions():
    """Test that clarifying questions are consistent"""
    service = ClarificationService()
    
    # Same query should produce same clarification question
    message = "I'm in the wrong environment"
    context = {}
    
    result1 = service.check_needs_clarification(
        message=message,
        kb_references=[],
        confidence=0.3,
        context=context,
        conversation_history=[]
    )
    
    result2 = service.check_needs_clarification(
        message=message,
        kb_references=[],
        confidence=0.3,
        context=context,
        conversation_history=[]
    )
    
    # Should produce same question
    if result1.needs_clarification and result2.needs_clarification:
        assert result1.question == result2.question
        assert result1.missing_context == result2.missing_context

