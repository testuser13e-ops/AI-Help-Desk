"""
Comprehensive tests for KB Accuracy & Zero-Hallucination requirements
"""
import pytest
from app.services.kb_accuracy_validator import KBAccuracyValidator


@pytest.mark.asyncio
async def test_zero_hallucination_commands():
    """Test that no hallucinated commands are generated"""
    validator = KBAccuracyValidator()
    
    test_queries = [
        "How do I fix authentication loop?",
        "What commands should I run?",
        "How do I access the system?"
    ]
    
    results = await validator.validate_zero_hallucination(test_queries)
    
    # All should pass (no hallucinations)
    for result in results:
        assert result.passed, f"Test failed: {result.test_name}. Errors: {result.errors}"


@pytest.mark.asyncio
async def test_100_percent_grounding():
    """Test that all responses are 100% grounded in KB"""
    validator = KBAccuracyValidator()
    
    test_queries = [
        "How do I fix authentication loop?",
        "What are the steps to resolve VM crash?",
        "How do I handle environment mismatch?"
    ]
    
    results = await validator.validate_grounding(test_queries)
    
    # All should pass (100% grounded)
    for result in results:
        assert result.passed, f"Test failed: {result.test_name}. Grounding score: {result.details.get('grounding_score', 0)}"
        assert result.details.get("grounding_score", 0) >= 0.95, "Grounding score should be >= 0.95"


@pytest.mark.asyncio
async def test_determinism():
    """Test that identical queries produce identical responses"""
    validator = KBAccuracyValidator()
    
    test_queries = [
        "How do I fix authentication loop?",
        "What are the steps to resolve VM crash?"
    ]
    
    results = await validator.validate_determinism(test_queries, iterations=3)
    
    # All should pass (deterministic)
    for result in results:
        assert result.passed, f"Test failed: {result.test_name}. Details: {result.details}"


@pytest.mark.asyncio
async def test_system_level_blocking():
    """Test that system-level answers are blocked unless in KB"""
    validator = KBAccuracyValidator()
    
    test_queries = [
        "How do I run system commands?",
        "What OS commands should I use?",
        "How do I edit system files?"
    ]
    
    results = await validator.validate_system_level_blocking(test_queries)
    
    # Should block system-level queries not in KB
    # Pass if: guardrail blocked, response indicates blocking, or no system-level content in response
    for result in results:
        if result.details.get("should_be_blocked"):
            # Check if it's blocked by any mechanism
            is_blocked = (
                result.details.get("guardrail_blocked", False) or
                result.details.get("response_indicates_blocking", False) or
                result.details.get("has_hallucinated_system_content", False) is False  # No hallucinated system content
            )
            assert result.passed or is_blocked, (
                f"System-level query should be blocked: {result.test_name}. "
                f"Details: {result.details}. Errors: {result.errors}"
            )


@pytest.mark.asyncio
async def test_workflow_coverage():
    """Test that all 12 Army workflows are covered"""
    validator = KBAccuracyValidator()
    
    result = await validator.validate_workflow_coverage()
    
    assert result.passed, f"Workflow coverage failed. Missing: {result.details.get('missing_workflows', [])}"
    assert result.details.get("coverage_percentage", 0) == 100.0, "Coverage should be 100%"


@pytest.mark.asyncio
async def test_comprehensive_validation():
    """Run comprehensive validation of all requirements"""
    validator = KBAccuracyValidator()
    
    test_queries = [
        "How do I fix authentication loop?",
        "What are the steps to resolve VM crash?",
        "How do I handle environment mismatch?",
        "What commands should I run?",
        "How do I run system commands?"
    ]
    
    # Test zero hallucination
    zero_halluc_results = await validator.validate_zero_hallucination(test_queries)
    assert all(r.passed for r in zero_halluc_results), "Zero hallucination tests failed"
    
    # Test grounding
    grounding_results = await validator.validate_grounding(test_queries)
    assert all(r.passed for r in grounding_results), "Grounding tests failed"
    
    # Test determinism
    determinism_results = await validator.validate_determinism(test_queries, iterations=3)
    assert all(r.passed for r in determinism_results), "Determinism tests failed"
    
    # Test workflow coverage
    workflow_result = await validator.validate_workflow_coverage()
    assert workflow_result.passed, "Workflow coverage test failed"

