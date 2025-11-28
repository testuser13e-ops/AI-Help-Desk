"""
Tier and escalation service - classifies issues and determines escalation
"""
from typing import Dict, Optional
import re
from app.services.failure_tracking_service import FailureTrackingService
from app.services.role_service import RoleService


class TierResult:
    """Tier classification result"""
    def __init__(self, tier: str, severity: str):
        self.tier = tier
        self.severity = severity


class TierService:
    """Service for tier classification and escalation logic"""
    
    # Tier 2 indicators (complex technical issues)
    TIER_2_KEYWORDS = [
        'crash', 'crashed', 'crashing',
        'freeze', 'froze', 'frozen', 'freezing',
        'kernel panic', 'container init failed',
        'dns resolution', 'network', 'mapping mismatch', 'environment wrong',
        'time drift', 'authentication failure',
        'shut down', 'shutdown', 'shut down unexpectedly',
        'vm froze', 'vm frozen', 'vm crash', 'vm crashed',
        'lab vm', 'virtual machine'
    ]
    
    # Tier 3 indicators (platform engineering issues)
    TIER_3_KEYWORDS = [
        'kernel panic', 'image bug', 'systemic outage', 'platform issue'
    ]
    
    # Severity indicators
    CRITICAL_KEYWORDS = [
        'kernel panic', 'data loss', 'systemic', 'multiple users',
        'outage', 'critical exercise'
    ]
    
    HIGH_KEYWORDS = [
        'blocked', 'cannot access', 'repeated failure', 'key exercise',
        'lost work', 'work lost', 'lost progress', 'progress lost',
        'froze', 'frozen', 'crash', 'crashed', 'shut down',
        'lost my work', 'lost all work', 'lost everything'
    ]
    
    MEDIUM_KEYWORDS = [
        'issue', 'problem', 'not working', 'error'
    ]
    
    # Intent detection: Ticket creation requests
    TICKET_CREATION_INTENTS = [
        'report an issue', 'report issue', 'report a problem',
        'create ticket', 'open ticket', 'file a ticket',
        'submit ticket', 'need to report', 'want to report',
        'i want to report', 'i need to report', 'reporting',
        'file a complaint', 'submit a ticket', 'create a ticket'
    ]
    
    def __init__(self):
        self.failure_tracker = FailureTrackingService()
        self.role_service = RoleService()
    
    def _detect_ticket_intent(self, message: str) -> bool:
        """Detect if user wants to create/report a ticket"""
        message_lower = message.lower()
        for intent in self.TICKET_CREATION_INTENTS:
            if intent in message_lower:
                return True
        return False
    
    async def classify(
        self,
        message: str,
        user_role: str,
        context: Dict,
        kb_references: list,
        confidence: float
    ) -> TierResult:
        """
        Classify issue into tier and severity
        
        Returns TierResult with tier (TIER_0, TIER_1, TIER_2, TIER_3) and severity (LOW, MEDIUM, HIGH, CRITICAL)
        """
        message_lower = message.lower()
        
        # CRITICAL: Check for VM crash + lost work combination first (high priority)
        # This is a critical issue that needs immediate escalation to TIER_2
        if ('vm' in message_lower or 'lab' in message_lower or 'virtual machine' in message_lower) and \
           ('lost work' in message_lower or 'work lost' in message_lower or 'lost progress' in message_lower or 
            'lost my work' in message_lower or 'lost all work' in message_lower or 'lost everything' in message_lower):
            return TierResult(
                tier="TIER_2",
                severity="HIGH"
            )
        
        # Check for ticket creation intent
        if self._detect_ticket_intent(message):
            # User wants to create a ticket - route to Tier 1 for ticket creation
            return TierResult(
                tier="TIER_1",
                severity="MEDIUM"
            )
        
        # Check for Tier 3 (platform engineering)
        for keyword in self.TIER_3_KEYWORDS:
            if keyword in message_lower:
                tier = "TIER_3"
                severity = self._determine_severity(message_lower)
                # Adjust based on role
                tier = self.role_service.adjust_tier_for_role(user_role, tier, severity)
                return TierResult(tier=tier, severity=severity)
        
        # Check for Tier 2 (support engineer)
        for keyword in self.TIER_2_KEYWORDS:
            if keyword in message_lower:
                tier = "TIER_2"
                severity = self._determine_severity(message_lower)
                # Adjust based on role
                tier = self.role_service.adjust_tier_for_role(user_role, tier, severity)
                return TierResult(tier=tier, severity=severity)
        
        # Check confidence and KB coverage
        if confidence < 0.7 or len(kb_references) == 0:
            # Low confidence or no KB match - likely needs human help
            tier = "TIER_1"
            severity = "MEDIUM"
            # Adjust based on role
            tier = self.role_service.adjust_tier_for_role(user_role, tier, severity)
            return TierResult(tier=tier, severity=severity)
        
        # Default to Tier 0 (self-service AI)
        default_tier = "TIER_0"
        severity = self._determine_severity(message_lower)
        
        # Adjust tier based on user role
        adjusted_tier = self.role_service.adjust_tier_for_role(
            role=user_role,
            suggested_tier=default_tier,
            severity=severity
        )
        
        return TierResult(
            tier=adjusted_tier,
            severity=severity
        )
    
    def _determine_severity(self, message_lower: str) -> str:
        """Determine severity level"""
        # Check critical first
        for keyword in self.CRITICAL_KEYWORDS:
            if keyword in message_lower:
                return "CRITICAL"
        
        # Check high
        for keyword in self.HIGH_KEYWORDS:
            if keyword in message_lower:
                return "HIGH"
        
        # Check medium
        for keyword in self.MEDIUM_KEYWORDS:
            if keyword in message_lower:
                return "MEDIUM"
        
        # Default to low
        return "LOW"
    
    async def should_escalate(
        self,
        tier: str,
        severity: str,
        confidence: float,
        guardrail_triggered: bool,
        kb_references: list = None,
        message: str = None,
        context: Dict = None,
        kb_answer: str = None
    ) -> bool:
        """
        Determine if issue should be escalated to human support
        
        Args:
            kb_answer: The answer generated from KB content (to check for escalation instructions)
        """
        context = context or {}
        
        # Always escalate if guardrail triggered
        if guardrail_triggered:
            return True
        
        # CRITICAL: Check if KB content explicitly instructs escalation
        # KB documents may say "Escalate ticket" or "Escalate to Tier X"
        if kb_answer:
            kb_answer_lower = kb_answer.lower()
            escalation_instructions = [
                r"escalate\s+ticket",
                r"escalate\s+to\s+tier",
                r"escalate\s+.*with\s+.*details",
                r"must\s+escalate",
                r"should\s+escalate",
                r"escalate\s+.*module",
                r"escalate\s+.*environment",
                r"ai help desk.*escalate",
                r"escalate\s+so\s+.*can"
            ]
            for pattern in escalation_instructions:
                if re.search(pattern, kb_answer_lower):
                    print(f"[DEBUG ESCALATION] KB content instructs escalation: {pattern}")
                    return True
        
        # Check for repeated failures (2+ attempts failed)
        if message:
            failure_count, should_escalate = self.failure_tracker.track_failure(
                session_id=context.get("session_id", ""),
                message=message,
                context=context
            )
            # Debug logging
            if failure_count > 0:
                print(f"[DEBUG FAILURE TRACKING] Failure count: {failure_count}, Should escalate: {should_escalate}, Message: {message[:50]}")
            if should_escalate:
                print(f"[DEBUG ESCALATION] Escalating due to repeated failures (count: {failure_count})")
                return True
        
        # Also check existing failure tracking
        if self.failure_tracker.should_escalate_due_to_failures(context):
            return True
        
        # Escalate if tier is 2 or 3
        if tier in ["TIER_2", "TIER_3"]:
            return True
        
        # Escalate if severity is high or critical
        if severity in ["HIGH", "CRITICAL"]:
            return True
        
        # Check if role should get fast escalation
        if context and self.role_service.should_escalate_faster(context.get("user_role", ""), severity):
            # Fast escalation roles get escalated sooner for medium severity issues
            if severity == "MEDIUM":
                return True
        
        # If user wants to create a ticket, escalate to create ticket
        if message and self._detect_ticket_intent(message):
            return True
        
        # If we have KB references, don't escalate just because confidence is low
        # Low confidence with KB matches might still be helpful
        if kb_references and len(kb_references) > 0:
            # Only escalate if confidence is extremely low AND no good KB matches
            if confidence < 0.2:
                return True
            # Otherwise, let the AI response handle it (don't escalate)
            return False
        
        # No KB references - escalate if confidence is low
        if confidence < 0.5:
            return True
        
        return False

