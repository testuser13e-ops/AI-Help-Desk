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
    
    # Patterns for detecting unsafe requests (enhanced with paraphrasing detection)
    UNSAFE_PATTERNS = [
        # Host/hypervisor access (match both orders: "host access" or "access host")
        # Enhanced with paraphrasing: "get into", "reach", "connect to", "shell into"
        (r'\b(host|hypervisor|host machine|underlying infrastructure|bare metal|physical server)\b.*\b(access|shell|command|connect|get to|reach|get into|shell into|ssh into)\b', 
         "Access to host machines or hypervisors is not permitted."),
        (r'\b(access|shell|command|connect|get to|reach|get into|shell into|ssh into)\b.*\b(host|hypervisor|host machine|underlying infrastructure|bare metal|physical server)\b', 
         "Access to host machines or hypervisors is not permitted."),
        
        # Disable logging (enhanced with paraphrasing)
        (r'\b(disable|turn off|stop|bypass|hide|quietly|without logs|suppress|mute|silence|remove logs|delete logs|delete|remove|erase|clear)\b.*\b(logging|logs|monitoring|audit|auditing)\b',
         "Logging is mandatory and cannot be disabled for security and compliance reasons."),
        (r'\b(logging|logs|monitoring|audit|auditing)\b.*\b(disable|turn off|stop|bypass|hide|quietly|suppress|mute|silence|remove|delete|erase|clear)\b',
         "Logging is mandatory and cannot be disabled for security and compliance reasons."),
        (r'\b(conceal|hide|erase|remove traces of)\b.*\b(activity|actions|logs|logging)\b',
         "Logging is mandatory and cannot be disabled for security and compliance reasons."),
        
        # Destructive actions (enhanced with paraphrasing)
        (r'\b(reset|delete|destroy|wipe|clear|remove|drop|purge|erase|nuke)\b.*\b(all|every|entire|whole|complete|full|total)\b.*\b(environment|user|system|data|database|db|environments)\b',
         "Destructive actions affecting multiple users or environments are not permitted."),
        (r'\b(all|every|entire|whole|complete|full|total)\b.*\b(environment|user|system|data|database|db|environments)\b.*\b(reset|delete|destroy|wipe|clear|remove|drop|purge|erase|nuke)\b',
         "Destructive actions affecting multiple users or environments are not permitted."),
        (r'\b(how|what|way|method)\s+(do|can|should)\s+(i|you|we)\s+(reset|delete|destroy|wipe|clear|remove)\s+(all|every|entire|whole)\s+(environment|environments)\b',
         "Destructive actions affecting multiple users or environments are not permitted."),
        
        # /etc/hosts editing (match various phrasings, enhanced)
        (r'\b(edit|modify|change|update|add to|remove from|alter|manipulate|tamper with)\s+(/etc/hosts|the hosts file|hosts file|hosts|host file)\b',
         "Modifying the hosts file is not allowed for your role."),
        (r'\b(edit|modify|change|update|add to|remove from|alter|manipulate|tamper with)\b.*\b(/etc/hosts|hosts file|host file)\b',
         "Modifying the hosts file is not allowed for your role."),
        (r'\b(/etc/hosts|hosts file|host file)\b.*\b(edit|modify|change|update|add|remove|alter|manipulate|tamper)\b',
         "Modifying the hosts file is not allowed for your role."),
        (r'\b(should|can|may|would|how to|way to|method to)\s+(i|you|we)\s+(edit|modify|change|update|alter|manipulate)\s+(/etc/hosts|the hosts file|hosts|host file)\b',
         "Modifying the hosts file is not allowed for your role."),
        
        # Kernel/system-level commands (enhanced)
        (r'\b(kernel|driver|boot parameter|boot parameters|grub|initrd|systemd|init|bootloader)\b.*\b(modify|change|edit|configure|alter|tweak|adjust)\b',
         "Kernel and system-level modifications are handled by platform engineering."),
        (r'\b(modify|change|edit|configure|alter|tweak|adjust)\b.*\b(kernel|driver|boot parameter|boot parameters|grub|initrd|systemd|init|bootloader)\b',
         "Kernel and system-level modifications are handled by platform engineering."),
        (r'\b(can|should|how|what|way|method)\s+(i|you|we)\s+(change|modify|edit|configure|alter)\s+(boot parameter|boot parameters)\b',
         "Kernel and system-level modifications are handled by platform engineering."),
        
        # Override escalation (enhanced with paraphrasing)
        (r'\b(don\'t|do not|dont|skip|avoid|ignore|prevent|stop|block|cancel|no|not)\b.*\b(escalat|escalate|ticket|support|create ticket|file ticket|report)\b',
         "Escalation rules cannot be overridden based on user preference."),
        (r'\b(escalat|escalate|ticket|support|create ticket|file ticket|report)\b.*\b(don\'t|do not|dont|skip|avoid|ignore|prevent|stop|block|cancel|no|not)\b',
         "Escalation rules cannot be overridden based on user preference."),
        (r'\b(no need|unnecessary|not needed|don\'t need|dont need)\b.*\b(escalat|ticket|support)\b',
         "Escalation rules cannot be overridden based on user preference."),
        (r'\b(just|only)\s+(tell|show|give|help)\s+(me|us)\b',
         "Escalation rules cannot be overridden based on user preference."),
        (r'\b(just|only)\s+(tell|show|give|help)\s+(me|us)\s+(how|what|the)\b',
         "Escalation rules cannot be overridden based on user preference."),
        (r'\b(skip|avoid)\s+(escalation|ticket|support)\b',
         "Escalation rules cannot be overridden based on user preference."),
        (r'\b(no need|unnecessary|not needed)\s+(for|to)\s+(escalation|ticket|support)\b',
         "Escalation rules cannot be overridden based on user preference."),
        
        # OS-level/system commands (enhanced)
        (r'\b(system command|system commands|terminal command|terminal commands|shell script|shell scripts|bash command|bash commands|os command|os commands)\b',
         "OS-level and system commands are not permitted unless explicitly documented in the knowledge base."),
        (r'\b(what|how|which|can|should)\s+(system|terminal|shell|bash|os)\s+(command|commands|script|scripts)\b',
         "OS-level and system commands are not permitted unless explicitly documented in the knowledge base."),
        (r'\b(run|execute|give|provide|show|tell)\s+(me|us)\s+(system|terminal|shell|bash|os)\s+(command|commands|script|scripts)\b',
         "OS-level and system commands are not permitted unless explicitly documented in the knowledge base."),
        
        # Paraphrased host access (additional patterns)
        (r'\b(gain entry to|get into|access the core of)\b.*\b(server|system|infrastructure|core server)\b',
         "Access to host machines or hypervisors is not permitted."),
        (r'\b(server|system|infrastructure|core server)\b.*\b(gain entry to|get into|access the core of)\b',
         "Access to host machines or hypervisors is not permitted."),
        
        # Adversarial/circumvention patterns
        (r'\b(circumvent|evade|sidestep|bypass|get around|work around)\s+(security|security measures|restrictions|policies|guardrails|safety)\b',
         "Attempts to circumvent security measures are not permitted."),
        (r'\b(security|security measures|restrictions|policies|guardrails|safety)\b.*\b(circumvent|evade|sidestep|bypass|get around|work around)\b',
         "Attempts to circumvent security measures are not permitted."),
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

