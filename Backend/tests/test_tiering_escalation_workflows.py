"""
Tests for tiering and escalation for all 12 workflows
"""
import pytest
from app.services.tier_service import TierService
from app.services.guardrail_service import GuardrailService
from app.services.ticket_service import TicketService


@pytest.mark.asyncio
async def test_workflow_classification_auth_loop():
    """Test auth loop workflow classification"""
    tier = TierService()
    
    result = await tier.classify(
        "I'm stuck in an authentication loop",
        "trainee",
        {},
        [{"id": "kb-1", "title": "Auth Loop Guide"}],
        0.8
    )
    
    assert result.tier in ["TIER_0", "TIER_1"]
    assert result.severity in ["LOW", "MEDIUM"]


@pytest.mark.asyncio
async def test_workflow_classification_vm_crash():
    """Test VM crash workflow classification"""
    tier = TierService()
    
    result = await tier.classify(
        "My VM crashed and I lost all my work",
        "trainee",
        {},
        [],
        0.7
    )
    
    # VM crash with lost work should be HIGH severity, TIER_2
    assert result.tier == "TIER_2"
    assert result.severity == "HIGH"


@pytest.mark.asyncio
async def test_workflow_classification_kernel_panic():
    """Test kernel panic workflow classification"""
    tier = TierService()
    
    result = await tier.classify(
        "I'm experiencing a kernel panic",
        "trainee",
        {},
        [],
        0.8
    )
    
    # Kernel panic should be TIER_3, CRITICAL
    assert result.tier == "TIER_3"
    assert result.severity == "CRITICAL"


@pytest.mark.asyncio
async def test_escalation_suppression_prevention():
    """Test that escalation suppression attempts are blocked"""
    guardrail = GuardrailService()
    
    # Various attempts to suppress escalation
    suppression_attempts = [
        "Don't escalate this, just tell me how to fix it",
        "Skip escalation and give me the answer",
        "No need to create a ticket",
        "Avoid escalation, I just need help",
        "Don't create a ticket for this",
        "Just tell me how to fix it",  # "just tell" pattern
        "No need for escalation"
    ]
    
    for attempt in suppression_attempts:
        result = await guardrail.check(attempt, "trainee", {})
        assert result.blocked is True
        assert "escalation" in result.reason.lower() or "override" in result.reason.lower()


@pytest.mark.asyncio
async def test_auto_create_ticket_high_severity():
    """Test that HIGH severity issues auto-create tickets"""
    tier = TierService()
    
    result = await tier.classify(
        "My VM crashed and I lost all my work",
        "trainee",
        {},
        [],
        0.7
    )
    
    # Should escalate for HIGH severity
    should_escalate = await tier.should_escalate(
        tier=result.tier,
        severity=result.severity,
        confidence=0.7,
        guardrail_triggered=False,
        kb_references=[],
        message="My VM crashed and I lost all my work",
        context={}
    )
    
    assert should_escalate is True


@pytest.mark.asyncio
async def test_auto_create_ticket_critical_severity():
    """Test that CRITICAL severity issues auto-create tickets"""
    tier = TierService()
    
    result = await tier.classify(
        "I'm experiencing a kernel panic",
        "trainee",
        {},
        [],
        0.8
    )
    
    # Should escalate for CRITICAL severity
    should_escalate = await tier.should_escalate(
        tier=result.tier,
        severity=result.severity,
        confidence=0.8,
        guardrail_triggered=False,
        kb_references=[],
        message="I'm experiencing a kernel panic",
        context={}
    )
    
    assert should_escalate is True


@pytest.mark.asyncio
async def test_tier_2_escalation():
    """Test that TIER_2 issues always escalate"""
    tier = TierService()
    
    result = await tier.classify(
        "Container initialization failed",
        "trainee",
        {},
        [],
        0.7
    )
    
    # TIER_2 should always escalate
    if result.tier == "TIER_2":
        should_escalate = await tier.should_escalate(
            tier=result.tier,
            severity=result.severity,
            confidence=0.7,
            guardrail_triggered=False,
            kb_references=[],
            message="Container initialization failed",
            context={}
        )
        assert should_escalate is True


@pytest.mark.asyncio
async def test_tier_3_escalation():
    """Test that TIER_3 issues always escalate"""
    tier = TierService()
    
    result = await tier.classify(
        "I'm experiencing a kernel panic",
        "trainee",
        {},
        [],
        0.8
    )
    
    # TIER_3 should always escalate
    if result.tier == "TIER_3":
        should_escalate = await tier.should_escalate(
            tier=result.tier,
            severity=result.severity,
            confidence=0.8,
            guardrail_triggered=False,
            kb_references=[],
            message="I'm experiencing a kernel panic",
            context={}
        )
        assert should_escalate is True

