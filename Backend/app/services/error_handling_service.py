"""
Error Handling Service - provides fail-safe behavior and fallback modes
"""
from typing import Dict, Optional, List
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class FallbackMode(Enum):
    """Fallback modes for error handling"""
    NORMAL = "normal"
    KB_ONLY = "kb_only"  # LLM unavailable, use KB-only responses
    OFFLINE = "offline"  # No internet, use cached KB
    DEGRADED = "degraded"  # Partial functionality


class ErrorHandlingService:
    """Service for handling errors and providing fail-safe behavior"""
    
    def __init__(self):
        self.current_mode = FallbackMode.NORMAL
        self.error_counts = {}
    
    def handle_llm_error(
        self,
        error: Exception,
        context: Dict
    ) -> Dict:
        """
        Handle LLM service errors
        
        Returns fallback response dict
        """
        error_type = type(error).__name__
        self.error_counts[error_type] = self.error_counts.get(error_type, 0) + 1
        
        logger.warning(f"LLM error ({error_type}): {str(error)}")
        
        # Switch to KB-only mode if LLM fails repeatedly
        if self.error_counts[error_type] >= 3:
            self.current_mode = FallbackMode.KB_ONLY
            logger.warning("Switching to KB-only mode due to repeated LLM failures")
        
        # Return KB-only fallback response
        return {
            "answer": "I'm experiencing technical difficulties with the AI service. Based on the knowledge base content I found, here's what I can tell you:\n\n[KB content would be inserted here]\n\nIf this doesn't resolve your issue, please contact support.",
            "confidence": 0.5,
            "kb_references": context.get("kb_references", []),
            "fallback_mode": "kb_only",
            "error": "LLM service unavailable"
        }
    
    def handle_vector_db_error(
        self,
        error: Exception,
        context: Dict
    ) -> Dict:
        """
        Handle vector database errors
        
        Returns fallback response dict
        """
        error_type = type(error).__name__
        logger.error(f"Vector DB error ({error_type}): {str(error)}")
        
        # Return safe fallback
        return {
            "answer": "I'm unable to search the knowledge base at the moment. Please try again in a few moments, or contact support if the issue persists.",
            "confidence": 0.0,
            "kb_references": [],
            "fallback_mode": "degraded",
            "error": "Vector database unavailable"
        }
    
    def handle_embedding_error(
        self,
        error: Exception,
        context: Dict
    ) -> Dict:
        """
        Handle embedding service errors
        
        Returns fallback response dict
        """
        error_type = type(error).__name__
        logger.error(f"Embedding error ({error_type}): {str(error)}")
        
        # Try keyword-based fallback
        return {
            "answer": "I'm experiencing issues with the search service. Please try rephrasing your question or contact support.",
            "confidence": 0.0,
            "kb_references": [],
            "fallback_mode": "degraded",
            "error": "Embedding service unavailable"
        }
    
    def handle_general_error(
        self,
        error: Exception,
        context: Dict
    ) -> Dict:
        """
        Handle general errors with safe fallback
        
        Returns safe error response
        """
        error_type = type(error).__name__
        logger.error(f"General error ({error_type}): {str(error)}", exc_info=True)
        
        # Never expose internal exception details
        return {
            "answer": "I encountered an error processing your request. Please try again or contact support if the issue persists.",
            "confidence": 0.0,
            "kb_references": [],
            "fallback_mode": "degraded",
            "error": "Internal error"
        }
    
    def is_offline_mode(self) -> bool:
        """Check if system is in offline mode"""
        return self.current_mode == FallbackMode.OFFLINE
    
    def set_offline_mode(self, enabled: bool):
        """Set offline mode (for air-gapped environments)"""
        if enabled:
            self.current_mode = FallbackMode.OFFLINE
            logger.info("Offline mode enabled")
        else:
            self.current_mode = FallbackMode.NORMAL
            logger.info("Offline mode disabled")
    
    def get_fallback_response(
        self,
        mode: FallbackMode,
        kb_content: Optional[str] = None
    ) -> Dict:
        """
        Get fallback response based on mode
        
        Args:
            mode: Fallback mode
            kb_content: Optional KB content to include
        
        Returns:
            Response dict
        """
        if mode == FallbackMode.KB_ONLY:
            if kb_content:
                return {
                    "answer": f"Based on the knowledge base:\n\n{kb_content}\n\nNote: AI enhancement is currently unavailable. This is a direct KB response.",
                    "confidence": 0.6,
                    "kb_references": [],
                    "fallback_mode": "kb_only"
                }
            else:
                return {
                    "answer": "I'm currently operating in KB-only mode. The knowledge base search is unavailable. Please contact support.",
                    "confidence": 0.0,
                    "kb_references": [],
                    "fallback_mode": "kb_only"
                }
        
        elif mode == FallbackMode.OFFLINE:
            return {
                "answer": "The system is operating in offline mode. Some features may be limited. Please contact support for assistance.",
                "confidence": 0.0,
                "kb_references": [],
                "fallback_mode": "offline"
            }
        
        elif mode == FallbackMode.DEGRADED:
            return {
                "answer": "The system is experiencing degraded performance. Please try again or contact support.",
                "confidence": 0.0,
                "kb_references": [],
                "fallback_mode": "degraded"
            }
        
        return {
            "answer": "An error occurred. Please try again.",
            "confidence": 0.0,
            "kb_references": [],
            "fallback_mode": "unknown"
        }
    
    def reset_error_counts(self):
        """Reset error counts (for recovery)"""
        self.error_counts = {}
        self.current_mode = FallbackMode.NORMAL

