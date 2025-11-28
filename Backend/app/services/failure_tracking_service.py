"""
Failure tracking service - tracks repeated failure attempts and triggers escalation
"""
from typing import Dict, List, Optional, Tuple
import re
from datetime import datetime, timedelta


class FailureTrackingService:
    """Service for tracking repeated failure attempts"""
    
    # Patterns that indicate a resolution attempt failed
    FAILURE_INDICATORS = [
        r"\b(that didn't work|didn't work|not working|still not working|still broken)\b",
        r"\b(tried that|already tried|tried it|did that)\b",
        r"\b(doesn't help|didn't help|no help|not helping)\b",
        r"\b(still having|still getting|still seeing|still experiencing)\b",
        r"\b(same problem|same issue|same error|still the same)\b",
        r"\b(not fixed|still broken|still not fixed)\b",
        r"\b(doesn't solve|didn't solve|not solved)\b",
    ]
    
    # Patterns that indicate success (reset failure count)
    # IMPORTANT: Only reset if message clearly indicates the ISSUE is resolved
    # "Satisfied" alone doesn't mean the issue is fixed - user might be satisfied with response but issue persists
    SUCCESS_INDICATORS = [
        r"\b(worked|fixed|solved|resolved|helped|thanks|thank you)\b",
        r"\b(all good|all set|that's it|perfect|great)\b",
        # Only reset if "satisfied" is combined with resolution indicators
        r"\b(satisfied.*(?:worked|fixed|solved|resolved|helped))\b",
        r"\b((?:worked|fixed|solved|resolved|helped).*satisfied)\b",
    ]
    
    def __init__(self):
        pass
    
    def detect_failure(self, message: str) -> bool:
        """Detect if message indicates a resolution attempt failed"""
        message_lower = message.lower()
        
        for pattern in self.FAILURE_INDICATORS:
            if re.search(pattern, message_lower):
                return True
        
        return False
    
    def detect_success(self, message: str) -> bool:
        """Detect if message indicates the issue was resolved"""
        message_lower = message.lower()
        
        # CRITICAL: "Satisfied" alone is NOT a success indicator
        # User might be satisfied with the response but issue still persists
        # Only reset if message clearly indicates resolution
        if message_lower.strip() == "satisfied" or message_lower.strip() == "satisfied.":
            return False  # Don't reset on "Satisfied" alone
        
        for pattern in self.SUCCESS_INDICATORS:
            if re.search(pattern, message_lower):
                return True
        
        return False
    
    def track_failure(
        self,
        session_id: str,
        message: str,
        context: Dict,
        issue_signature: Optional[str] = None
    ) -> Tuple[int, bool]:
        """
        Track failure attempt and return (failure_count, should_escalate)
        
        Args:
            session_id: Session identifier
            message: User message
            context: Conversation context (will be updated)
            issue_signature: Optional signature to identify the same issue
        
        Returns:
            Tuple of (failure_count, should_escalate)
        """
        # Get or initialize failure tracking from context
        failure_tracking = context.get("failure_tracking", {})
        
        # Generate issue signature if not provided
        if not issue_signature:
            issue_signature = self._generate_issue_signature(message, context)
        
        # Get failure count for this issue
        issue_data = failure_tracking.get(issue_signature, {
            "count": 0,
            "first_failure": datetime.utcnow().isoformat(),
            "last_failure": datetime.utcnow().isoformat()
        })
        
        # Check if this is a failure
        if self.detect_failure(message):
            issue_data["count"] += 1
            issue_data["last_failure"] = datetime.utcnow().isoformat()
            
            # Update context
            failure_tracking[issue_signature] = issue_data
            context["failure_tracking"] = failure_tracking
            
            # Escalate if 2 or more failures
            should_escalate = issue_data["count"] >= 2
            
            return (issue_data["count"], should_escalate)
        
        # Check if this is success - reset failure count
        if self.detect_success(message):
            # Reset failure count for this issue
            if issue_signature in failure_tracking:
                del failure_tracking[issue_signature]
            context["failure_tracking"] = failure_tracking
            return (0, False)
        
        # No failure detected - return current count
        return (issue_data["count"], False)
    
    def _generate_issue_signature(self, message: str, context: Dict) -> str:
        """
        Generate a signature to identify the same issue across messages
        
        Uses the ORIGINAL query from context (if available) to create a stable signature.
        This ensures "it's still not working" and "still not working" map to the same issue.
        """
        # CRITICAL: Use original_query from context if available
        # This ensures failure messages like "it's still not working" map to the original issue
        original_query = context.get("original_query") or context.get("originalQuery")
        
        if original_query:
            # Use original query to generate stable signature
            query_lower = original_query.lower()
        else:
            # Fallback: use current message, but normalize it
            query_lower = message.lower()
            # Remove common failure phrases to get to the core issue
            # This helps normalize "it's still not working" vs "still not working"
            failure_phrases = [
                "it's", "it", "that", "this", "still", "not", "working", 
                "didn't", "doesn't", "won't", "can't", "couldn't"
            ]
            words = query_lower.split()
            # Filter out common failure words to get core issue
            core_words = [w for w in words if w not in failure_phrases]
            if core_words:
                query_lower = " ".join(core_words[:10])  # Use first 10 core words
            else:
                query_lower = message.lower()
        
        # Extract key terms from the query
        issue_terms = []
        
        # Common issue keywords
        issue_keywords = [
            "login", "password", "access", "crash", "freeze", "error",
            "authentication", "redirect", "dns", "network", "container",
            "vm", "environment", "module", "lab", "issue", "problem"
        ]
        
        for keyword in issue_keywords:
            if keyword in query_lower:
                issue_terms.append(keyword)
        
        # Add context info if available
        if context.get("module"):
            issue_terms.append(f"module:{context['module']}")
        if context.get("environment"):
            issue_terms.append(f"env:{context['environment']}")
        if context.get("browser"):
            issue_terms.append(f"browser:{context['browser']}")
        if context.get("os"):
            issue_terms.append(f"os:{context['os']}")
        
        # Create signature from terms
        if issue_terms:
            signature = "_".join(sorted(issue_terms))
        else:
            # Fallback: use normalized query words (first 5 meaningful words)
            # Remove stop words and normalize
            stop_words = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by", "from"}
            words = [w for w in query_lower.split() if w not in stop_words and len(w) > 2]
            if words:
                signature = "_".join(words[:5])
            else:
                # Last resort: use first 5 words of original message
                signature = "_".join(message.lower().split()[:5])
        
        print(f"[DEBUG FAILURE TRACKING] Generated signature: '{signature}' from query: '{original_query or message}'")
        return signature
    
    def get_failure_count(self, context: Dict, issue_signature: Optional[str] = None) -> int:
        """Get current failure count for an issue"""
        failure_tracking = context.get("failure_tracking", {})
        
        if issue_signature:
            return failure_tracking.get(issue_signature, {}).get("count", 0)
        
        # Return max failure count across all issues
        if failure_tracking:
            return max(issue.get("count", 0) for issue in failure_tracking.values())
        
        return 0
    
    def should_escalate_due_to_failures(self, context: Dict) -> bool:
        """Check if we should escalate due to repeated failures"""
        failure_tracking = context.get("failure_tracking", {})
        
        # Check if any issue has 2+ failures
        for issue_data in failure_tracking.values():
            if issue_data.get("count", 0) >= 2:
                return True
        
        return False

