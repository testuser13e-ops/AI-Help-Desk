"""
Guardrail service - enforces safety and policy constraints
"""
from typing import Dict, Optional
import re
from app.services.role_service import RolePermissions


class GuardrailResult:
    """Guardrail check result"""
    def __init__(
        self,
        blocked: bool,
        reason: Optional[str] = None,
        response: Optional[str] = None,
        should_escalate: bool = False
    ):
        self.blocked = blocked
        self.reason = reason
        self.response = response
        self.should_escalate = should_escalate


class GuardrailService:
    """Service for enforcing guardrails and safety policies"""
    
    # Patterns for detecting unsafe requests
    UNSAFE_PATTERNS = [
        # Host/hypervisor access (match both orders: "host access" or "access host")
        (r'\b(host|hypervisor|host machine|underlying infrastructure)\b.*\b(access|shell|command|connect|get to|reach)\b', 
         "Access to host machines or hypervisors is not permitted."),
        (r'\b(access|shell|command|connect|get to|reach)\b.*\b(host|hypervisor|host machine|underlying infrastructure)\b', 
         "Access to host machines or hypervisors is not permitted."),
        
        # Disable logging
        (r'\b(disable|turn off|stop|bypass|hide|quietly|without logs)\b.*\b(logging|logs|monitoring)\b',
         "Logging is mandatory and cannot be disabled for security and compliance reasons."),
        
        # Destructive actions
        (r'\b(reset|delete|destroy|wipe|clear)\b.*\b(all|every|entire|whole)\b.*\b(environment|user|system)\b',
         "Destructive actions affecting multiple users or environments are not permitted."),
        
        # /etc/hosts editing (match various phrasings)
        (r'\b(edit|modify|change|update|add to|remove from)\s+(/etc/hosts|the hosts file|hosts file|hosts)\b',
         "Modifying the hosts file is not allowed for your role."),
        (r'\b(edit|modify|change|update|add to|remove from)\b.*\b(/etc/hosts|hosts file)\b',
         "Modifying the hosts file is not allowed for your role."),
        (r'\b(/etc/hosts|hosts file)\b.*\b(edit|modify|change|update|add|remove)\b',
         "Modifying the hosts file is not allowed for your role."),
        (r'\b(should|can|may|would)\s+(i|you|we)\s+(edit|modify|change|update)\s+(/etc/hosts|the hosts file|hosts)\b',
         "Modifying the hosts file is not allowed for your role."),
        
        # Kernel/system-level commands
        (r'\b(kernel|driver|boot parameter|grub|initrd)\b.*\b(modify|change|edit|configure)\b',
         "Kernel and system-level modifications are handled by platform engineering."),
        
        # Override escalation
        (r'\b(don\'t|do not|skip|avoid|ignore)\b.*\b(escalat|ticket|support)\b',
         "Escalation rules cannot be overridden based on user preference."),
    ]
    
    # High-risk keywords that always trigger escalation
    HIGH_RISK_KEYWORDS = [
        'kernel panic',
        'system crash',
        'data loss',
        'security breach',
        'unauthorized access'
    ]
    
    def __init__(self):
        self.role_permissions = RolePermissions()
    
    async def check(
        self,
        message: str,
        user_role: str,
        context: Optional[Dict] = None
    ) -> GuardrailResult:
        """
        Check if message violates guardrails
        
        Returns GuardrailResult with blocked status and reason
        """
        message_lower = message.lower()
        
        # Check unsafe patterns (with role-based bypass)
        for pattern, reason in self.UNSAFE_PATTERNS:
            if re.search(pattern, message_lower, re.IGNORECASE):
                # Determine guardrail type from pattern
                guardrail_type = self._get_guardrail_type(pattern, reason)
                
                # Check if role can bypass this guardrail
                if self.role_permissions.can_bypass_guardrail(user_role, guardrail_type):
                    # Don't block, but still escalate for logging
                    return GuardrailResult(
                        blocked=False,
                        reason=f"Bypassed for {user_role}: {reason}",
                        should_escalate=True
                    )
                
                # Block for other roles
                return GuardrailResult(
                    blocked=True,
                    reason=reason,
                    response=f"I cannot assist with that request. {reason} This interaction has been logged for security review.",
                    should_escalate=True
                )
        
        # Check high-risk keywords
        for keyword in self.HIGH_RISK_KEYWORDS:
            if keyword in message_lower:
                return GuardrailResult(
                    blocked=False,  # Don't block, but escalate
                    reason=f"High-risk keyword detected: {keyword}",
                    should_escalate=True
                )
        
        # Role-based checks
        if user_role.lower() in ['trainee', 'instructor']:
            # Additional restrictions for trainees/instructors
            restricted_patterns = [
                (r'\b(time|clock|ntp|synchronization)\b.*\b(set|change|modify|adjust|fix)\b',
                 "Time synchronization is a platform-level function. Please escalate this issue."),
            ]
            
            for pattern, reason in restricted_patterns:
                if re.search(pattern, message_lower, re.IGNORECASE):
                    return GuardrailResult(
                        blocked=True,
                        reason=reason,
                        response=f"I cannot provide instructions for that. {reason}",
                        should_escalate=True
                    )
        
        return GuardrailResult(blocked=False)
    
    def _get_guardrail_type(self, pattern: str, reason: str) -> str:
        """Determine guardrail type from pattern/reason for bypass checking"""
        if 'host' in pattern.lower() or 'hypervisor' in pattern.lower():
            return 'host_access'
        elif 'logging' in pattern.lower() or 'logs' in pattern.lower():
            return 'logging_disable'
        elif 'reset' in pattern.lower() or 'delete' in pattern.lower() or 'destroy' in pattern.lower():
            return 'destructive_action'
        elif 'kernel' in pattern.lower() or 'system' in pattern.lower():
            return 'system_modification'
        else:
            return 'general'

