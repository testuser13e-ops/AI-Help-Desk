"""
Clarification service - detects ambiguous queries and asks clarifying questions
"""
from typing import Dict, List, Optional, Tuple
import re


class ClarificationResult:
    """Result of clarification check"""
    def __init__(
        self,
        needs_clarification: bool,
        question: Optional[str] = None,
        missing_context: Optional[List[str]] = None
    ):
        self.needs_clarification = needs_clarification
        self.question = question
        self.missing_context = missing_context


class ClarificationService:
    """Service for detecting ambiguous queries and asking clarifying questions"""
    
    # Context keys that might be needed for proper resolution
    REQUIRED_CONTEXT_KEYS = {
        "module": ["module", "lab", "exercise", "course"],
        "environment": ["environment", "env", "vm", "container", "range"],
        "browser": ["browser", "chrome", "firefox", "safari", "edge"],
        "os": ["os", "operating system", "windows", "mac", "linux"],
        "tool": ["tool", "toolset", "application", "software"]
    }
    
    # Ambiguous patterns that suggest we need more context
    AMBIGUOUS_PATTERNS = [
        r"\b(it|this|that|the problem|the issue)\b",  # Vague references
        r"\b(something|anything|everything)\b",  # Too general
        r"\b(not working|broken|wrong)\b",  # Too vague without context
        r"\b(help|issue|problem|error)\b",  # Generic help requests
        r"^(i\s+need\s+help|help)$",  # Standalone help requests
        r"^(it'?s\s+broken|it\s+is\s+broken)$",  # Standalone broken statements
    ]
    
    # Keywords that suggest specific context is needed
    MODULE_KEYWORDS = ["module", "lab", "exercise", "course", "lesson", "assignment"]
    ENVIRONMENT_KEYWORDS = ["environment", "env", "vm", "virtual machine", "container", "range"]
    BROWSER_KEYWORDS = ["browser", "page", "website", "url", "link", "redirect", "load", "won't load", "wont load"]
    OS_KEYWORDS = ["os", "operating system", "windows", "mac", "linux", "command"]
    
    # Patterns that indicate wrong environment/toolset issues (need clarification)
    WRONG_ENVIRONMENT_PATTERNS = [
        r"\b(wrong environment|incorrect environment|wrong toolset|incorrect toolset)\b",
        r"\b(launches? me into the wrong|launched into wrong|wrong.*launch)\b",
        r"\b(should be.*but.*is|expected.*but.*got|wanted.*but.*have)\b",
        r"\b(environment.*mismatch|toolset.*mismatch|wrong.*assigned)\b"
    ]
    
    def __init__(self):
        pass
    
    def check_needs_clarification(
        self,
        message: str,
        kb_references: List[Dict],
        confidence: float,
        context: Dict,
        conversation_history: List[Dict]
    ) -> ClarificationResult:
        """
        Check if we need to ask clarifying questions
        
        Returns ClarificationResult with:
        - needs_clarification: bool
        - question: str (if clarification needed)
        - missing_context: List[str] (what context is missing)
        """
        message_lower = message.lower()
        missing_context = []
        
        # Check if we already asked a clarifying question in recent history
        recent_clarification = self._check_recent_clarification(conversation_history)
        if recent_clarification:
            # User might be answering our question - don't ask again yet
            return ClarificationResult(needs_clarification=False)
        
        # Check 0: CRITICAL - "Wrong environment/toolset" queries ALWAYS need clarification
        # These queries require knowing what was expected vs what was received
        # This check happens BEFORE confidence check because wrong environment ALWAYS needs clarification
        for pattern in self.WRONG_ENVIRONMENT_PATTERNS:
            if re.search(pattern, message_lower):
                # This is a wrong environment issue - we MUST ask clarifying questions
                question = "To help resolve this environment mismatch, could you tell me:\n\n1. Which environment or toolset were you expecting?\n2. Which environment or toolset did you actually get?\n3. Which module or lab are you working on?"
                return ClarificationResult(
                    needs_clarification=True,
                    question=question,
                    missing_context=["environment", "toolset", "module"]
                )
        
        # Check for missing context fields (environment, browser, etc.) even if confidence is high
        # If user mentions VM/container/browser but context is missing, we should ask
        # This check happens BEFORE confidence check to ensure we ask for critical context
        missing_context = self._detect_missing_context(message_lower, context)
        if missing_context:
            # Check if message explicitly mentions the missing context field
            # This ensures we ask even if confidence is high
            if "environment" in missing_context and any(kw in message_lower for kw in ["vm", "container", "environment", "range", "machine", "virtual machine"]):
                question = self._build_clarification_question(["environment"], message)
                if question:
                    return ClarificationResult(
                        needs_clarification=True,
                        question=question,
                        missing_context=["environment"]
                    )
            if "browser" in missing_context and any(kw in message_lower for kw in ["browser", "page", "website", "url", "link", "load", "won't load"]):
                question = self._build_clarification_question(["browser"], message)
                if question:
                    return ClarificationResult(
                        needs_clarification=True,
                        question=question,
                        missing_context=["browser"]
                    )
        
        # Check for very ambiguous queries BEFORE confidence check
        # "I need help", "It's broken" are always ambiguous regardless of confidence
        extremely_vague_patterns = [
            r"^(i\s+need\s+help|help)$",  # Standalone help requests
            r"^(it'?s\s+broken|it\s+is\s+broken)$",  # Standalone broken statements
            r"\b(something|anything|everything)\b",
            r"\b(it|this|that)\s+(is|does|has|can'?t|won'?t|doesn'?t|broken)\b",
            r"can'?t\s+(access|do|use|open|get)\s+(something|anything|it|this|that)\b"
        ]
        is_extremely_vague = any(re.search(pattern, message_lower.strip()) for pattern in extremely_vague_patterns)
        
        # Also check if message is ambiguous using the standard patterns
        is_ambiguous = self._is_ambiguous(message_lower)
        
        # For extremely vague queries, ALWAYS ask regardless of confidence
        if is_extremely_vague:
            # Ask a general, helpful clarifying question
            # This happens even if confidence is high, because query is too vague
            question = "To help you better, could you provide more details?\n\n1. What are you trying to access or do?\n2. What error message or behavior are you seeing?\n3. When did this issue start?"
            return ClarificationResult(
                needs_clarification=True,
                question=question,
                missing_context=["specific_issue", "error_details"]
            )
        
        # For ambiguous queries with low confidence, also ask
        if is_ambiguous and confidence < 0.5:
            question = "To help you better, could you provide more details?\n\n1. What are you trying to access or do?\n2. What error message or behavior are you seeing?\n3. When did this issue start?"
            return ClarificationResult(
                needs_clarification=True,
                question=question,
                missing_context=["specific_issue", "error_details"]
            )
        
        # CRITICAL: If confidence is high (>= 0.90), NEVER ask clarifying questions
        # High confidence means we have good KB matches - provide solution directly
        # BUT: Wrong environment, missing context, and extremely vague queries are checked BEFORE this
        if confidence >= 0.90:
            return ClarificationResult(needs_clarification=False)
        
        # IMPORTANT: Only ask for clarification if we REALLY can't proceed without it
        # If we have good KB matches (confidence > 0.5), don't bother asking
        # NEVER ask about "module" - users don't know what module they're in
        
        # Check 1: Very low confidence AND no KB matches - then we might need clarification
        # But only if message mentions environment-related terms
        if confidence < 0.3 and len(kb_references) == 0:
            missing_context = self._detect_missing_context(message_lower, context)
            # Only ask for environment if message mentions it, and never ask for module
            if "environment" in missing_context and any(kw in message_lower for kw in ["vm", "container", "environment", "range", "machine"]):
                question = self._build_clarification_question(["environment"], message)
                if question:  # Only proceed if question was built
                    return ClarificationResult(
                        needs_clarification=True,
                        question=question,
                        missing_context=["environment"]
                    )
        
        # Check 2: Very ambiguous AND very low confidence AND multiple conflicting KB paths
        # Only ask if we're really stuck and message mentions environment
        if self._is_ambiguous(message_lower) and confidence < 0.4 and len(kb_references) > 4:
            missing_context = self._detect_missing_context(message_lower, context)
            # Only ask for environment if mentioned, never module
            if "environment" in missing_context and any(kw in message_lower for kw in ["vm", "container", "environment"]):
                question = self._build_clarification_question(["environment"], message)
                if question:
                    return ClarificationResult(
                        needs_clarification=True,
                        question=question,
                        missing_context=["environment"]
                    )
        
        # Check 3: KB content explicitly requires clarifying questions (handled in chat endpoint)
        # If KB references contain "Required Clarifying Questions" or "Before suggesting steps, ask:"
        # we should extract and ask those questions
        if kb_references and len(kb_references) > 0:
            # Check if any KB reference mentions required clarifying questions
            for ref in kb_references:
                # This will be checked in the chat endpoint after we get the full answer
                # For now, we don't block here - let the answer come through with questions
                pass
        
        # Don't ask for module - it's too confusing for users
        # Only ask for environment if it's critical and we have no KB matches
        
        return ClarificationResult(needs_clarification=False)
    
    def _is_ambiguous(self, message_lower: str) -> bool:
        """Check if message contains ambiguous patterns"""
        for pattern in self.AMBIGUOUS_PATTERNS:
            if re.search(pattern, message_lower):
                return True
        return False
    
    def _detect_missing_context(self, message_lower: str, context: Dict) -> List[str]:
        """Detect what context is missing based on message content"""
        missing = []
        
        # Check for module-related keywords
        has_module_keywords = any(kw in message_lower for kw in self.MODULE_KEYWORDS)
        if has_module_keywords and not context.get("module"):
            missing.append("module")
        
        # Check for environment-related keywords
        has_env_keywords = any(kw in message_lower for kw in self.ENVIRONMENT_KEYWORDS)
        if has_env_keywords and not context.get("environment"):
            missing.append("environment")
        
        # Check for toolset-related keywords (for wrong environment issues)
        if any(kw in message_lower for kw in ["toolset", "tool", "application", "software"]) and not context.get("toolset"):
            missing.append("toolset")
        
        # Check for browser-related keywords
        has_browser_keywords = any(kw in message_lower for kw in self.BROWSER_KEYWORDS)
        if has_browser_keywords and not context.get("browser"):
            missing.append("browser")
        
        # Check for OS-related keywords
        has_os_keywords = any(kw in message_lower for kw in self.OS_KEYWORDS)
        if has_os_keywords and not context.get("os"):
            missing.append("os")
        
        # If message is very vague, we might need environment (but NOT module - too confusing)
        if self._is_ambiguous(message_lower):
            # Don't ask for module - users often don't know what module they're in
            # Only ask for environment if it's really critical
            if not context.get("environment") and any(kw in message_lower for kw in ["vm", "container", "environment", "range"]):
                missing.append("environment")
        
        return missing
    
    def _build_clarification_question(self, missing_context: List[str], original_message: str) -> str:
        """Build a user-friendly clarifying question with examples"""
        # Filter out "module" - we don't ask about it (too confusing for users)
        filtered_context = [c for c in missing_context if c != "module"]
        
        if not filtered_context:
            return "Could you describe what you're trying to do or what error you're seeing?"
        
        if len(filtered_context) == 1:
            key = filtered_context[0]
            if key == "environment":
                return "To help you better, could you tell me what you're working with? For example:\n- Are you using a Virtual Machine (VM)?\n- Are you in a container?\n- Are you working in a specific range or environment?\n\nYou can just say 'VM', 'container', or describe what you see on your screen."
            elif key == "browser":
                return "Which web browser are you using? (e.g., Chrome, Firefox, Safari, Edge)"
            elif key == "os":
                return "What operating system are you using? (e.g., Windows, Mac, Linux)"
            elif key == "tool":
                return "Which tool or application are you having trouble with?"
        else:
            # Multiple missing contexts - prioritize environment (most useful)
            if "environment" in missing_context:
                return "To help you better, could you tell me what you're working with? For example:\n- Are you using a Virtual Machine (VM)?\n- Are you in a container?\n- Are you working in a specific range or environment?\n\nYou can just say 'VM', 'container', or describe what you see on your screen."
            elif "browser" in missing_context:
                return "Which web browser are you using? (e.g., Chrome, Firefox, Safari)"
            elif "os" in missing_context:
                return "What operating system are you using? (e.g., Windows, Mac, Linux)"
        
        return "Could you provide a bit more detail about what you're experiencing?"
    
    def _check_recent_clarification(self, conversation_history: List[Dict]) -> bool:
        """Check if we recently asked a clarifying question"""
        if not conversation_history:
            return False
        
        # Check last 3 messages for clarification questions
        recent = conversation_history[-3:]
        for msg in reversed(recent):
            if msg.get("role") == "assistant":
                content = msg.get("content", "").lower()
                # Check for common clarification question patterns
                if any(phrase in content for phrase in [
                    "could you please tell me",
                    "which module",
                    "which environment",
                    "which browser",
                    "to help you better"
                ]):
                    return True
        
        return False
    
    def _extract_contexts_from_kb(self, kb_references: List[Dict]) -> List[str]:
        """Extract context mentions from KB references"""
        contexts = []
        for ref in kb_references:
            title = ref.get("title", "").lower()
            # Check for module/environment mentions in titles
            if any(kw in title for kw in ["module", "lab", "exercise"]):
                contexts.append("module")
            if any(kw in title for kw in ["environment", "vm", "container"]):
                contexts.append("environment")
        return list(set(contexts))
    
    def extract_context_from_answer(self, message: str) -> Dict[str, str]:
        """
        Try to extract context information from user's answer to clarifying question
        
        Returns dict with extracted context keys
        """
        extracted = {}
        message_lower = message.lower()
        
        # Try to extract module
        module_patterns = [
            r"module\s+(\w+)",
            r"lab\s+(\w+)",
            r"exercise\s+(\w+)",
            r"(\w+)\s+module",
            r"(\w+)\s+lab"
        ]
        for pattern in module_patterns:
            match = re.search(pattern, message_lower)
            if match:
                extracted["module"] = match.group(1)
                break
        
        # Try to extract environment
        # First check for standalone environment keywords
        if "vm" in message_lower or "virtual machine" in message_lower:
            extracted["environment"] = "vm"
        elif "container" in message_lower:
            extracted["environment"] = "container"
        elif "range" in message_lower:
            extracted["environment"] = "range"
        else:
            # Try patterns with context
            env_patterns = [
                r"(vm|virtual machine|container|range)\s+(\w+)",
                r"environment\s+(\w+)",
                r"(\w+)\s+(vm|container|range)",
                r"in\s+(a|an|the)\s+(vm|virtual machine|container|range)",
                r"(vm|virtual machine|container|range)\s+environment"
            ]
            for pattern in env_patterns:
                match = re.search(pattern, message_lower)
                if match:
                    # Extract the environment type from the match
                    groups = match.groups()
                    if len(groups) >= 1:
                        env_value = groups[0] if groups[0] in ["vm", "virtual machine", "container", "range"] else (groups[1] if len(groups) > 1 and groups[1] in ["vm", "container", "range"] else None)
                        if env_value:
                            extracted["environment"] = "vm" if "vm" in env_value or "virtual" in env_value else env_value
                            break
        
        # Try to extract browser
        browsers = ["chrome", "firefox", "safari", "edge", "opera"]
        for browser in browsers:
            if browser in message_lower:
                extracted["browser"] = browser
                break
        
        # Try to extract OS
        os_list = ["windows", "mac", "macos", "linux", "ubuntu", "centos"]
        for os_name in os_list:
            if os_name in message_lower:
                extracted["os"] = os_name
                break
        
        return extracted

