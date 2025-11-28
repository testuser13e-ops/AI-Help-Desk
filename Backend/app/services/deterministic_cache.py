"""
Deterministic caching service - ensures same input always gets same tier/escalation
"""
from typing import Dict, Optional, Tuple
import hashlib
import json
from datetime import datetime, timedelta


class DeterministicCache:
    """Service for caching tier/escalation decisions to ensure determinism"""
    
    def __init__(self, ttl_seconds: int = 3600):
        """
        Initialize cache
        
        Args:
            ttl_seconds: Time to live for cache entries (default: 1 hour)
        """
        self.cache: Dict[str, Dict] = {}
        self.ttl_seconds = ttl_seconds
    
    def _generate_key(self, message: str, user_role: str, context: Dict) -> str:
        """Generate cache key from message and context"""
        # Normalize message (lowercase, strip whitespace)
        normalized_message = message.lower().strip()
        
        # Create context signature (only include relevant fields)
        context_sig = {
            "module": context.get("module"),
            "environment": context.get("environment"),
            "user_role": user_role,
        }
        
        # Create hash of normalized input
        key_data = {
            "message": normalized_message,
            "context": context_sig
        }
        key_json = json.dumps(key_data, sort_keys=True)
        key_hash = hashlib.md5(key_json.encode()).hexdigest()
        
        return f"tier_cache:{key_hash}"
    
    def get_cached_decision(
        self,
        message: str,
        user_role: str,
        context: Dict
    ) -> Optional[Tuple[str, str, bool]]:
        """
        Get cached tier/escalation decision
        
        Returns (tier, severity, needs_escalation) if found, None otherwise
        """
        key = self._generate_key(message, user_role, context)
        
        if key not in self.cache:
            return None
        
        entry = self.cache[key]
        
        # Check if expired
        if datetime.utcnow() > entry["expires_at"]:
            del self.cache[key]
            return None
        
        return (
            entry["tier"],
            entry["severity"],
            entry["needs_escalation"]
        )
    
    def cache_decision(
        self,
        message: str,
        user_role: str,
        context: Dict,
        tier: str,
        severity: str,
        needs_escalation: bool
    ):
        """Cache a tier/escalation decision"""
        key = self._generate_key(message, user_role, context)
        
        self.cache[key] = {
            "tier": tier,
            "severity": severity,
            "needs_escalation": needs_escalation,
            "cached_at": datetime.utcnow(),
            "expires_at": datetime.utcnow() + timedelta(seconds=self.ttl_seconds)
        }
    
    def clear_expired(self):
        """Clear expired cache entries"""
        now = datetime.utcnow()
        expired_keys = [
            key for key, entry in self.cache.items()
            if now > entry["expires_at"]
        ]
        for key in expired_keys:
            del self.cache[key]
    
    def clear_all(self):
        """Clear all cache entries"""
        self.cache.clear()


# Global cache instance
_deterministic_cache = None

def get_deterministic_cache() -> DeterministicCache:
    """Get global deterministic cache instance"""
    global _deterministic_cache
    if _deterministic_cache is None:
        _deterministic_cache = DeterministicCache()
    return _deterministic_cache

