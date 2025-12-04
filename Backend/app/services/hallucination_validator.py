"""
Hallucination Validator - ensures responses are 100% grounded in KB content
"""
from typing import Dict, List, Optional, Tuple
import re
from urllib.parse import urlparse


class HallucinationValidationResult:
    """Result of hallucination validation"""
    def __init__(
        self,
        is_valid: bool,
        detected_hallucinations: List[str],
        warnings: List[str]
    ):
        self.is_valid = is_valid
        self.detected_hallucinations = detected_hallucinations
        self.warnings = warnings


class HallucinationValidator:
    """Service for validating that responses contain no hallucinated content"""
    
    # Patterns that indicate potential hallucinations
    COMMAND_PATTERNS = [
        r'\b(sudo|su -|chmod|chown|rm -rf|kill|systemctl|service|docker|kubectl)\s+',
        r'\b(cd|ls|cat|grep|find|ps|top|netstat|ifconfig|ipconfig)\s+',
        r'\b(ssh|scp|rsync|curl|wget|ping|traceroute)\s+',
        r'\b(git|npm|pip|apt|yum|brew)\s+(install|update|upgrade)',
    ]
    
    # URL patterns
    URL_PATTERNS = [
        r'https?://[^\s]+',
        r'www\.[^\s]+',
        r'[a-zA-Z0-9-]+\.(com|org|net|edu|gov|io|dev)[^\s]*',
    ]
    
    # File path patterns (OS-specific)
    FILE_PATH_PATTERNS = [
        r'/[a-zA-Z0-9_/-]+\.(sh|py|js|json|yaml|yml|conf|config|log)',
        r'[C-Z]:\\[a-zA-Z0-9_\\-]+\.(exe|bat|ps1|dll|ini|conf)',
        r'~/[a-zA-Z0-9_/-]+',
    ]
    
    # System-level patterns
    SYSTEM_LEVEL_PATTERNS = [
        r'\b(/etc|/var|/usr|/bin|/sbin|/opt|C:\\Windows|C:\\Program Files)\b',
        r'\b(registry|regedit|gpedit|msconfig)\b',
    ]
    
    def __init__(self):
        pass
    
    def validate_response(
        self,
        response: str,
        kb_chunks: List[Dict],
        kb_content: str
    ) -> HallucinationValidationResult:
        """
        Validate that response contains no hallucinated content
        
        Args:
            response: The generated response
            kb_chunks: List of KB chunks used to generate response
            kb_content: Combined KB content text
        
        Returns:
            HallucinationValidationResult
        """
        detected_hallucinations = []
        warnings = []
        
        # Combine all KB content for validation
        all_kb_content = kb_content.lower()
        if kb_chunks:
            for chunk in kb_chunks:
                chunk_content = chunk.get("content", "").lower()
                all_kb_content += " " + chunk_content
        
        response_lower = response.lower()
        
        # Check for commands
        commands = self._extract_commands(response)
        for command in commands:
            if not self._is_in_kb(command, all_kb_content):
                detected_hallucinations.append(f"Hallucinated command: {command}")
        
        # Check for URLs
        urls = self._extract_urls(response)
        for url in urls:
            if not self._is_in_kb(url, all_kb_content):
                detected_hallucinations.append(f"Hallucinated URL: {url}")
        
        # Check for file paths
        file_paths = self._extract_file_paths(response)
        for path in file_paths:
            if not self._is_in_kb(path, all_kb_content):
                detected_hallucinations.append(f"Hallucinated file path: {path}")
        
        # Check for system-level references
        system_refs = self._extract_system_level_refs(response)
        for ref in system_refs:
            if not self._is_in_kb(ref, all_kb_content):
                warnings.append(f"Potential system-level reference not in KB: {ref}")
        
        # Check for OS-specific commands not in KB
        os_commands = self._extract_os_commands(response)
        for cmd in os_commands:
            if not self._is_in_kb(cmd, all_kb_content):
                detected_hallucinations.append(f"Hallucinated OS command: {cmd}")
        
        is_valid = len(detected_hallucinations) == 0
        
        return HallucinationValidationResult(
            is_valid=is_valid,
            detected_hallucinations=detected_hallucinations,
            warnings=warnings
        )
    
    def _extract_commands(self, text: str) -> List[str]:
        """Extract potential command-line commands from text"""
        commands = []
        for pattern in self.COMMAND_PATTERNS:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                # Extract command and next few words
                start = match.start()
                end = min(start + 100, len(text))
                command = text[start:end].split('\n')[0].strip()
                commands.append(command)
        return list(set(commands))
    
    def _extract_urls(self, text: str) -> List[str]:
        """Extract URLs from text"""
        urls = []
        for pattern in self.URL_PATTERNS:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                url = match.group(0)
                # Validate it's a real URL
                try:
                    parsed = urlparse(url)
                    if parsed.scheme or parsed.netloc:
                        urls.append(url)
                except:
                    pass
        return list(set(urls))
    
    def _extract_file_paths(self, text: str) -> List[str]:
        """Extract file paths from text"""
        paths = []
        for pattern in self.FILE_PATH_PATTERNS:
            matches = re.finditer(pattern, text)
            for match in matches:
                path = match.group(0)
                paths.append(path)
        return list(set(paths))
    
    def _extract_system_level_refs(self, text: str) -> List[str]:
        """Extract system-level references from text"""
        refs = []
        for pattern in self.SYSTEM_LEVEL_PATTERNS:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                ref = match.group(0)
                refs.append(ref)
        return list(set(refs))
    
    def _extract_os_commands(self, text: str) -> List[str]:
        """Extract OS-specific commands"""
        os_commands = []
        # Windows commands
        windows_cmds = re.findall(r'\b(ipconfig|regedit|gpedit|msconfig|sfc|dism)\b', text, re.IGNORECASE)
        # Linux commands
        linux_cmds = re.findall(r'\b(ifconfig|systemctl|journalctl|dmesg|sysctl)\b', text, re.IGNORECASE)
        os_commands.extend(windows_cmds)
        os_commands.extend(linux_cmds)
        return list(set(os_commands))
    
    def _is_in_kb(self, content: str, kb_content: str) -> bool:
        """
        Check if content appears in KB (fuzzy matching)
        
        Uses normalized comparison to handle variations
        """
        content_normalized = re.sub(r'[^\w\s]', '', content.lower())
        kb_normalized = re.sub(r'[^\w\s]', '', kb_content.lower())
        
        # Check for exact match
        if content_normalized in kb_normalized:
            return True
        
        # Check for word-level match (all significant words appear)
        content_words = set(word for word in content_normalized.split() if len(word) > 3)
        if not content_words:
            return True  # Empty or too short, assume OK
        
        kb_words = set(kb_normalized.split())
        
        # If most words appear, consider it in KB
        matching_words = content_words & kb_words
        match_ratio = len(matching_words) / len(content_words) if content_words else 0
        
        return match_ratio >= 0.7  # 70% word match threshold
    
    def sanitize_response(self, response: str, kb_chunks: List[Dict]) -> str:
        """
        Sanitize response by removing hallucinated content
        
        Returns sanitized response
        """
        validation = self.validate_response(response, kb_chunks, "")
        
        if validation.is_valid:
            return response
        
        # Remove detected hallucinations
        sanitized = response
        for hallucination in validation.detected_hallucinations:
            # Extract the problematic content from the message
            if "command:" in hallucination:
                content = hallucination.split("command:")[-1].strip()
                sanitized = sanitized.replace(content, "[Command removed - not in KB]")
            elif "URL:" in hallucination:
                content = hallucination.split("URL:")[-1].strip()
                sanitized = sanitized.replace(content, "[URL removed - not in KB]")
            elif "file path:" in hallucination:
                content = hallucination.split("file path:")[-1].strip()
                sanitized = sanitized.replace(content, "[Path removed - not in KB]")
        
        return sanitized

