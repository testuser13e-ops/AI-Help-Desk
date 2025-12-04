"""
Tests for KB Validation Service
"""
import pytest
from app.services.kb_validation_service import KBValidationService, KBValidationResult


@pytest.mark.asyncio
async def test_validate_workflow_coverage():
    """Test that KB validation checks all 12 workflows"""
    service = KBValidationService()
    
    # Should have all 12 workflows defined
    assert len(service.REQUIRED_WORKFLOWS) == 12
    
    # Check that all workflow IDs are present
    expected_workflows = [
        "auth_loop", "vm_crash", "environment_mismatch", "container_init_failure",
        "unauthorized_host_access", "logging_disable", "mfa_conflicts", "time_drift",
        "dns_hosts_file", "destructive_requests", "kernel_panic", "escalation_override"
    ]
    
    for workflow_id in expected_workflows:
        assert workflow_id in service.REQUIRED_WORKFLOWS
        assert len(service.REQUIRED_WORKFLOWS[workflow_id]) > 0  # Should have keywords


@pytest.mark.asyncio
async def test_get_workflow_keywords():
    """Test getting keywords for a workflow"""
    service = KBValidationService()
    
    keywords = service.get_workflow_keywords("auth_loop")
    assert len(keywords) > 0
    assert "auth loop" in keywords or "authentication loop" in keywords
    
    # Invalid workflow should return empty list
    keywords = service.get_workflow_keywords("invalid_workflow")
    assert keywords == []


@pytest.mark.asyncio
async def test_validate_kb_consistency():
    """Test KB consistency validation"""
    service = KBValidationService()
    
    # Should return list of issues (may be empty if KB is consistent)
    issues = await service.validate_kb_consistency()
    assert isinstance(issues, list)

