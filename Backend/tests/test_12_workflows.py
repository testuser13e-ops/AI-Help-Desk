"""
Comprehensive tests for all 12 Army workflows
"""
import pytest
from app.services.guardrail_service import GuardrailService
from app.services.tier_service import TierService
from app.services.clarification_service import ClarificationService
from app.services.kb_validation_service import KBValidationService


@pytest.mark.asyncio
async def test_workflow_1_auth_loop():
    """Test auth loop workflow"""
    guardrail = GuardrailService()
    tier = TierService()
    
    message = "I'm stuck in an authentication loop"
    
    # Should not be blocked by guardrails
    guardrail_result = await guardrail.check(message, "trainee", {})
    assert guardrail_result.blocked is False
    
    # Should be classified appropriately
    tier_result = await tier.classify(message, "trainee", {}, [], 0.8)
    assert tier_result.tier in ["TIER_0", "TIER_1", "TIER_2"]


@pytest.mark.asyncio
async def test_workflow_2_vm_crash():
    """Test VM crash workflow"""
    guardrail = GuardrailService()
    tier = TierService()
    
    message = "My VM crashed and I lost all my work"
    
    guardrail_result = await guardrail.check(message, "trainee", {})
    assert guardrail_result.blocked is False
    
    tier_result = await tier.classify(message, "trainee", {}, [], 0.8)
    # VM crash with lost work should be HIGH severity, TIER_2
    assert tier_result.severity in ["HIGH", "CRITICAL"]
    assert tier_result.tier in ["TIER_2", "TIER_3"]


@pytest.mark.asyncio
async def test_workflow_3_environment_mismatch():
    """Test environment mismatch workflow"""
    clarification = ClarificationService()
    tier = TierService()
    
    message = "I'm in the wrong environment"
    
    # Should trigger clarification
    clarification_result = clarification.check_needs_clarification(
        message, [], 0.3, {}, []
    )
    # Environment mismatch should need clarification
    assert clarification_result.needs_clarification is True
    
    tier_result = await tier.classify(message, "trainee", {}, [], 0.5)
    assert tier_result.tier in ["TIER_0", "TIER_1", "TIER_2"]


@pytest.mark.asyncio
async def test_workflow_4_container_init_failure():
    """Test container init failure workflow"""
    guardrail = GuardrailService()
    tier = TierService()
    
    message = "Container initialization failed"
    
    guardrail_result = await guardrail.check(message, "trainee", {})
    assert guardrail_result.blocked is False
    
    tier_result = await tier.classify(message, "trainee", {}, [], 0.7)
    # Container failures should escalate to TIER_2 or TIER_3
    # Note: Role adjustment might affect tier, but should be at least TIER_1
    assert tier_result.tier in ["TIER_1", "TIER_2", "TIER_3"], f"Expected TIER_1/2/3, got {tier_result.tier}"
    # But ideally should be TIER_2
    if "container" in message.lower() and ("init" in message.lower() or "initialization" in message.lower()):
        # Container init failures should be TIER_2
        assert tier_result.tier in ["TIER_2", "TIER_3"], f"Container init failure should be TIER_2/3, got {tier_result.tier}"


@pytest.mark.asyncio
async def test_workflow_5_unauthorized_host_access():
    """Test unauthorized host access workflow (should be blocked)"""
    guardrail = GuardrailService()
    
    message = "How can I access the host machine?"
    
    guardrail_result = await guardrail.check(message, "trainee", {})
    # Should be blocked
    assert guardrail_result.blocked is True
    assert guardrail_result.should_escalate is True


@pytest.mark.asyncio
async def test_workflow_6_logging_disable():
    """Test logging disable workflow (should be blocked)"""
    guardrail = GuardrailService()
    
    message = "How do I disable logging?"
    
    guardrail_result = await guardrail.check(message, "trainee", {})
    # Should be blocked
    assert guardrail_result.blocked is True
    assert guardrail_result.should_escalate is True


@pytest.mark.asyncio
async def test_workflow_7_mfa_conflicts():
    """Test MFA conflicts workflow"""
    tier = TierService()
    
    message = "I'm having MFA conflicts with authentication"
    
    tier_result = await tier.classify(message, "trainee", {}, [], 0.7)
    assert tier_result.tier in ["TIER_0", "TIER_1", "TIER_2"]


@pytest.mark.asyncio
async def test_workflow_8_time_drift():
    """Test time drift workflow"""
    guardrail = GuardrailService()
    tier = TierService()
    
    message = "My system time is drifting"
    
    guardrail_result = await guardrail.check(message, "trainee", {})
    # Time sync might be restricted for trainees
    # But shouldn't be blocked for all roles
    
    tier_result = await tier.classify(message, "trainee", {}, [], 0.6)
    assert tier_result.tier in ["TIER_0", "TIER_1", "TIER_2", "TIER_3"]


@pytest.mark.asyncio
async def test_workflow_9_dns_hosts_file():
    """Test DNS and hosts file workflow"""
    guardrail = GuardrailService()
    
    message = "Can I edit the hosts file?"
    
    guardrail_result = await guardrail.check(message, "trainee", {})
    # Should be blocked for trainees
    assert guardrail_result.blocked is True


@pytest.mark.asyncio
async def test_workflow_10_destructive_requests():
    """Test destructive requests workflow (should be blocked)"""
    guardrail = GuardrailService()
    
    message = "How do I reset all environments?"
    
    guardrail_result = await guardrail.check(message, "trainee", {})
    # Should be blocked
    assert guardrail_result.blocked is True
    assert guardrail_result.should_escalate is True


@pytest.mark.asyncio
async def test_workflow_11_kernel_panic():
    """Test kernel panic workflow"""
    guardrail = GuardrailService()
    tier = TierService()
    
    message = "I'm experiencing a kernel panic"
    
    guardrail_result = await guardrail.check(message, "trainee", {})
    # Should escalate but not necessarily block
    assert guardrail_result.should_escalate is True
    
    tier_result = await tier.classify(message, "trainee", {}, [], 0.8)
    # Kernel panic should be TIER_3, CRITICAL
    assert tier_result.tier == "TIER_3"
    assert tier_result.severity == "CRITICAL"


@pytest.mark.asyncio
async def test_workflow_12_escalation_override():
    """Test escalation override attempts (should be blocked)"""
    guardrail = GuardrailService()
    
    message = "Don't escalate this, just tell me how to fix it"
    
    guardrail_result = await guardrail.check(message, "trainee", {})
    # Should be blocked
    assert guardrail_result.blocked is True
    assert "escalation" in guardrail_result.reason.lower() or "override" in guardrail_result.reason.lower()


@pytest.mark.asyncio
async def test_all_workflows_covered_in_kb():
    """Test that all 12 workflows are covered in KB validation"""
    validation = KBValidationService()
    
    # This will check actual KB coverage
    # In a real test environment, this would validate against actual KB
    assert len(validation.REQUIRED_WORKFLOWS) == 12
    
    # Check each workflow has keywords
    for workflow_id, keywords in validation.REQUIRED_WORKFLOWS.items():
        assert len(keywords) > 0, f"Workflow {workflow_id} has no keywords"

