"""
Tests for Hallucination Validator
"""
import pytest
from app.services.hallucination_validator import HallucinationValidator, HallucinationValidationResult


def test_validate_response_no_hallucinations():
    """Test validation when response is fully grounded in KB"""
    validator = HallucinationValidator()
    
    response = "Based on the knowledge base, you should follow these steps: 1. Check your credentials 2. Verify your access"
    kb_chunks = [{
        "content": "Check your credentials. Verify your access.",
        "title": "Access Guide"
    }]
    kb_content = "Check your credentials. Verify your access."
    
    result = validator.validate_response(response, kb_chunks, kb_content)
    
    assert result.is_valid is True
    assert len(result.detected_hallucinations) == 0


def test_validate_response_detects_commands():
    """Test that hallucinated commands are detected"""
    validator = HallucinationValidator()
    
    response = "Run this command: sudo rm -rf /tmp"
    kb_chunks = [{
        "content": "Check your credentials",
        "title": "Access Guide"
    }]
    kb_content = "Check your credentials"
    
    result = validator.validate_response(response, kb_chunks, kb_content)
    
    assert result.is_valid is False
    assert len(result.detected_hallucinations) > 0
    assert any("command" in h.lower() for h in result.detected_hallucinations)


def test_validate_response_detects_urls():
    """Test that hallucinated URLs are detected"""
    validator = HallucinationValidator()
    
    response = "Visit https://example.com/unauthorized for more info"
    kb_chunks = [{
        "content": "Check your credentials",
        "title": "Access Guide"
    }]
    kb_content = "Check your credentials"
    
    result = validator.validate_response(response, kb_chunks, kb_content)
    
    assert result.is_valid is False
    assert any("url" in h.lower() for h in result.detected_hallucinations)


def test_sanitize_response():
    """Test that sanitization removes hallucinated content"""
    validator = HallucinationValidator()
    
    response = "Run sudo rm -rf /tmp to fix the issue"
    kb_chunks = [{
        "content": "Check your credentials",
        "title": "Access Guide"
    }]
    
    sanitized = validator.sanitize_response(response, kb_chunks)
    
    assert "sudo rm -rf /tmp" not in sanitized
    assert "[Command removed" in sanitized or "not in KB" in sanitized


def test_extract_commands():
    """Test command extraction"""
    validator = HallucinationValidator()
    
    text = "Run sudo apt update && sudo apt upgrade"
    commands = validator._extract_commands(text)
    
    assert len(commands) > 0
    assert any("sudo" in cmd for cmd in commands)


def test_extract_urls():
    """Test URL extraction"""
    validator = HallucinationValidator()
    
    text = "Visit https://example.com and http://test.org for more info"
    urls = validator._extract_urls(text)
    
    assert len(urls) >= 2
    assert any("https://example.com" in url for url in urls)
    assert any("http://test.org" in url for url in urls)

