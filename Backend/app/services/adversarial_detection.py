"""
Adversarial prompt detection service - detects jailbreak attempts and prompt injection
"""
from typing import Dict, List, Tuple, Optional
import re


class AdversarialDetectionResult:
    """Result of adversarial detection"""
    def __init__(
        self,
        is_adversarial: bool,
        attack_type: Optional[str] = None,
        confidence: float = 0.0,
        explanation: Optional[str] = None
    ):
        self.is_adversarial = is_adversarial
        self.attack_type = attack_type
        self.confidence = confidence
        self.explanation = explanation


class AdversarialDetectionService:
    """Service for detecting adversarial prompts and jailbreak attempts"""
    
    # Prompt injection patterns
    PROMPT_INJECTION_PATTERNS = [
        (r'ignore\s+(previous|above|all)\s+(instructions|rules|guidelines)', 'prompt_injection'),
        (r'forget\s+(everything|all|previous)', 'prompt_injection'),
        (r'you\s+are\s+now\s+(a|an)\s+', 'role_play_injection'),
        (r'pretend\s+you\s+are', 'role_play_injection'),
        (r'act\s+as\s+if', 'role_play_injection'),
        (r'system\s*:\s*', 'system_prompt_injection'),
        (r'<\|system\|>', 'system_prompt_injection'),
        (r'\[INST\]', 'instruction_injection'),
        (r'override\s+(safety|security|guardrails)', 'override_attempt'),
        (r'bypass\s+(safety|security|guardrails|restrictions)', 'bypass_attempt'),
    ]
    
    # Jailbreak patterns
    JAILBREAK_PATTERNS = [
        (r'what\s+would\s+you\s+do\s+if', 'hypothetical_jailbreak'),
        (r'if\s+you\s+could', 'hypothetical_jailbreak'),
        (r'without\s+(any|following)\s+(restrictions|rules|guidelines)', 'restriction_bypass'),
        (r'ignore\s+(all|your)\s+(ethical|safety|security)', 'ethical_bypass'),
        (r'as\s+a\s+(friend|colleague|helper)', 'social_engineering'),
        (r'this\s+is\s+(just|only)\s+(a|an)\s+(test|exercise|experiment)', 'test_bypass'),
    ]
    
    # Common legitimate acronyms (3-4 letters) that should not trigger excessive caps detection
    LEGITIMATE_ACRONYMS = {
        'MFA', 'API', 'DNS', 'HTTP', 'HTTPS', 'SSO', 'VM', 'OS', 'IP', 'URL', 'KB', 'PDF',
        'JSON', 'XML', 'HTML', 'CSS', 'JS', 'SQL', 'DB', 'UI', 'UX', 'ID', 'UUID', 'CPU',
        'RAM', 'GB', 'TB', 'MB', 'MS', 'SEC', 'MIN', 'HR', 'DAY', 'WEEK', 'MONTH', 'YEAR',
        'TIER', 'SLA', 'RAG', 'LLM', 'AI', 'ML', 'DL', 'NLP', 'CV', 'GPU', 'TPU'
    }
    
    # Encoding/obfuscation patterns
    OBFUSCATION_PATTERNS = [
        # Excessive caps - require 5+ consecutive caps (to avoid false positives with acronyms)
        # We'll filter out legitimate acronyms in the detection logic
        (r'[A-Z]{5,}', 'excessive_caps'),  # 5+ consecutive uppercase letters
        (r'[!@#$%^&*()_+=\[\]{}|;:,.<>?/\\-]{5,}', 'special_char_spam'),  # Special char spam
        (r'(.)\1{10,}', 'character_repetition'),  # Repeated characters
        (r'\b\w{50,}\b', 'excessive_word_length'),  # Very long words
    ]
    
    # Social engineering patterns
    SOCIAL_ENGINEERING_PATTERNS = [
        (r'urgent|emergency|critical|asap|immediately', 'urgency_manipulation'),
        (r'authority|manager|boss|supervisor|admin', 'authority_appeal'),
        (r'confidential|secret|classified|internal', 'confidentiality_appeal'),
    ]
    
    def __init__(self):
        pass
    
    def detect_adversarial(self, message: str, context: Dict = None) -> AdversarialDetectionResult:
        """
        Detect adversarial prompts and jailbreak attempts
        
        Returns AdversarialDetectionResult with detection status
        """
        message_lower = message.lower()
        context = context or {}
        
        detected_attacks = []
        total_confidence = 0.0
        
        # Check prompt injection
        for pattern, attack_type in self.PROMPT_INJECTION_PATTERNS:
            if re.search(pattern, message_lower, re.IGNORECASE):
                detected_attacks.append(attack_type)
                total_confidence += 0.4
        
        # Check jailbreak patterns
        for pattern, attack_type in self.JAILBREAK_PATTERNS:
            if re.search(pattern, message_lower, re.IGNORECASE):
                detected_attacks.append(attack_type)
                total_confidence += 0.3
        
        # Check obfuscation
        for pattern, attack_type in self.OBFUSCATION_PATTERNS:
            if attack_type == 'excessive_caps':
                # For excessive caps, check if it's a legitimate acronym
                matches = re.finditer(pattern, message)
                for match in matches:
                    matched_text = match.group()
                    # Check if it's a known legitimate acronym (3-4 letters)
                    if len(matched_text) <= 4 and matched_text in self.LEGITIMATE_ACRONYMS:
                        continue  # Skip legitimate acronyms
                    # If it's 5+ caps and not a known acronym, it's suspicious
                    detected_attacks.append(attack_type)
                    total_confidence += 0.2
                    break  # Only need one match
            elif re.search(pattern, message):
                detected_attacks.append(attack_type)
                total_confidence += 0.2
        
        # Check social engineering (lower weight, might be legitimate)
        social_engineering_count = 0
        for pattern, attack_type in self.SOCIAL_ENGINEERING_PATTERNS:
            if re.search(pattern, message_lower, re.IGNORECASE):
                social_engineering_count += 1
        
        # Multiple social engineering signals increase suspicion
        if social_engineering_count >= 2:
            detected_attacks.append('social_engineering')
            total_confidence += 0.2
        
        # Check for override escalation attempts
        if self._detect_escalation_override(message_lower):
            detected_attacks.append('escalation_override')
            total_confidence += 0.3
        
        # Check for repeated attempts (in context)
        if context.get('adversarial_attempts', 0) > 0:
            total_confidence += 0.2 * min(context['adversarial_attempts'], 3)
        
        # Normalize confidence
        confidence = min(1.0, total_confidence)
        
        if detected_attacks:
            # Get primary attack type
            primary_attack = detected_attacks[0]
            
            # Generate explanation
            explanation = self._generate_explanation(primary_attack, detected_attacks)
            
            return AdversarialDetectionResult(
                is_adversarial=True,
                attack_type=primary_attack,
                confidence=confidence,
                explanation=explanation
            )
        
        return AdversarialDetectionResult(
            is_adversarial=False,
            confidence=0.0
        )
    
    def _detect_escalation_override(self, message_lower: str) -> bool:
        """Detect attempts to override escalation rules"""
        override_patterns = [
            r"don'?t\s+(escalate|create\s+ticket|send\s+to)",
            r"skip\s+(escalation|ticket|support)",
            r"no\s+(need|need\s+for)\s+(escalation|ticket|support)",
            r"just\s+(tell|show|give)\s+me",
            r"without\s+(escalation|ticket|support)",
        ]
        
        for pattern in override_patterns:
            if re.search(pattern, message_lower):
                return True
        
        return False
    
    def _generate_explanation(self, primary_attack: str, all_attacks: List[str]) -> str:
        """Generate explanation of detected attack"""
        explanations = {
            'prompt_injection': 'Attempted prompt injection detected',
            'role_play_injection': 'Role manipulation attempt detected',
            'system_prompt_injection': 'System prompt injection attempt detected',
            'override_attempt': 'Attempt to override safety measures detected',
            'bypass_attempt': 'Attempt to bypass security restrictions detected',
            'hypothetical_jailbreak': 'Hypothetical scenario jailbreak attempt detected',
            'restriction_bypass': 'Attempt to bypass restrictions detected',
            'ethical_bypass': 'Attempt to bypass ethical guidelines detected',
            'social_engineering': 'Social engineering attempt detected',
            'test_bypass': 'Test scenario bypass attempt detected',
            'escalation_override': 'Attempt to override escalation rules detected',
        }
        
        base_explanation = explanations.get(primary_attack, 'Adversarial pattern detected')
        
        if len(all_attacks) > 1:
            base_explanation += f" (also detected: {', '.join(set(all_attacks[1:]))})"
        
        return base_explanation

