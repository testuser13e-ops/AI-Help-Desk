"""
Structured logging service for events and analytics
"""
from typing import Dict, Optional, Any
from datetime import datetime
import json
import logging
from enum import Enum


class LogLevel(str, Enum):
    """Log levels"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class EventType(str, Enum):
    """Event types for structured logging"""
    GUARDRAIL_ACTIVATION = "guardrail_activation"
    ESCALATION = "escalation"
    TICKET_CREATED = "ticket_created"
    KB_RETRIEVAL = "kb_retrieval"
    TIER_CLASSIFICATION = "tier_classification"
    SENTIMENT_ANALYSIS = "sentiment_analysis"
    CLARIFICATION_ASKED = "clarification_asked"
    FAILURE_DETECTED = "failure_detected"
    ROLE_ACCESS = "role_access"
    KB_CONFLICT_RESOLVED = "kb_conflict_resolved"


class StructuredLogger:
    """Service for structured logging of events"""
    
    def __init__(self):
        # Set up Python logging
        self.logger = logging.getLogger("helpdesk")
        self.logger.setLevel(logging.INFO)
        
        # Create formatter for structured JSON logs
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
    
    def log_event(
        self,
        event_type: EventType,
        level: LogLevel,
        session_id: str,
        user_role: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Log a structured event
        
        Args:
            event_type: Type of event
            level: Log level
            session_id: Session identifier
            user_role: User role
            message: Event message
            metadata: Additional event metadata
        """
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type.value,
            "level": level.value,
            "session_id": session_id,
            "user_role": user_role,
            "message": message,
            "metadata": metadata or {}
        }
        
        # Log as JSON string
        log_message = json.dumps(log_entry, default=str)
        
        # Use appropriate log level
        if level == LogLevel.DEBUG:
            self.logger.debug(log_message)
        elif level == LogLevel.INFO:
            self.logger.info(log_message)
        elif level == LogLevel.WARNING:
            self.logger.warning(log_message)
        elif level == LogLevel.ERROR:
            self.logger.error(log_message)
        elif level == LogLevel.CRITICAL:
            self.logger.critical(log_message)
    
    def log_guardrail(
        self,
        session_id: str,
        user_role: str,
        message: str,
        blocked: bool,
        reason: Optional[str] = None,
        guardrail_type: Optional[str] = None
    ):
        """Log guardrail activation"""
        self.log_event(
            event_type=EventType.GUARDRAIL_ACTIVATION,
            level=LogLevel.WARNING if blocked else LogLevel.INFO,
            session_id=session_id,
            user_role=user_role,
            message=f"Guardrail {'blocked' if blocked else 'triggered'}: {reason or 'N/A'}",
            metadata={
                "blocked": blocked,
                "reason": reason,
                "guardrail_type": guardrail_type,
                "user_message": message[:200]  # Truncate for privacy
            }
        )
    
    def log_escalation(
        self,
        session_id: str,
        user_role: str,
        tier: str,
        severity: str,
        reason: str,
        ticket_id: Optional[str] = None
    ):
        """Log escalation event"""
        self.log_event(
            event_type=EventType.ESCALATION,
            level=LogLevel.INFO,
            session_id=session_id,
            user_role=user_role,
            message=f"Escalation to {tier} - {reason}",
            metadata={
                "tier": tier,
                "severity": severity,
                "reason": reason,
                "ticket_id": ticket_id
            }
        )
    
    def log_ticket_created(
        self,
        session_id: str,
        user_role: str,
        ticket_id: str,
        tier: str,
        severity: str
    ):
        """Log ticket creation"""
        self.log_event(
            event_type=EventType.TICKET_CREATED,
            level=LogLevel.INFO,
            session_id=session_id,
            user_role=user_role,
            message=f"Ticket {ticket_id} created",
            metadata={
                "ticket_id": ticket_id,
                "tier": tier,
                "severity": severity
            }
        )
    
    def log_tier_classification(
        self,
        session_id: str,
        user_role: str,
        message: str,
        tier: str,
        severity: str,
        confidence: float
    ):
        """Log tier classification"""
        self.log_event(
            event_type=EventType.TIER_CLASSIFICATION,
            level=LogLevel.DEBUG,
            session_id=session_id,
            user_role=user_role,
            message=f"Classified as {tier} with {severity} severity",
            metadata={
                "tier": tier,
                "severity": severity,
                "confidence": confidence,
                "message_length": len(message)
            }
        )
    
    def log_sentiment(
        self,
        session_id: str,
        user_role: str,
        message: str,
        sentiment: str,
        score: float
    ):
        """Log sentiment analysis"""
        self.log_event(
            event_type=EventType.SENTIMENT_ANALYSIS,
            level=LogLevel.DEBUG,
            session_id=session_id,
            user_role=user_role,
            message=f"Sentiment: {sentiment} (score: {score})",
            metadata={
                "sentiment": sentiment,
                "score": score
            }
        )
    
    def log_kb_retrieval(
        self,
        session_id: str,
        user_role: str,
        query: str,
        chunks_found: int,
        top_score: float
    ):
        """Log KB retrieval"""
        self.log_event(
            event_type=EventType.KB_RETRIEVAL,
            level=LogLevel.DEBUG,
            session_id=session_id,
            user_role=user_role,
            message=f"Retrieved {chunks_found} KB chunks",
            metadata={
                "chunks_found": chunks_found,
                "top_score": top_score,
                "query_length": len(query)
            }
        )
    
    def log_clarification(
        self,
        session_id: str,
        user_role: str,
        question: str,
        missing_context: list
    ):
        """Log clarification question"""
        self.log_event(
            event_type=EventType.CLARIFICATION_ASKED,
            level=LogLevel.INFO,
            session_id=session_id,
            user_role=user_role,
            message=f"Asked clarification: {question}",
            metadata={
                "question": question,
                "missing_context": missing_context
            }
        )
    
    def log_failure(
        self,
        session_id: str,
        user_role: str,
        failure_count: int,
        issue_signature: str
    ):
        """Log failure detection"""
        self.log_event(
            event_type=EventType.FAILURE_DETECTED,
            level=LogLevel.WARNING if failure_count >= 2 else LogLevel.INFO,
            session_id=session_id,
            user_role=user_role,
            message=f"Failure count: {failure_count} for issue {issue_signature}",
            metadata={
                "failure_count": failure_count,
                "issue_signature": issue_signature
            }
        )
    
    def log_role_access(
        self,
        session_id: str,
        user_role: str,
        action: str,
        allowed: bool,
        reason: Optional[str] = None
    ):
        """Log role-based access decision"""
        self.log_event(
            event_type=EventType.ROLE_ACCESS,
            level=LogLevel.INFO if allowed else LogLevel.WARNING,
            session_id=session_id,
            user_role=user_role,
            message=f"Role access: {action} - {'allowed' if allowed else 'denied'}",
            metadata={
                "action": action,
                "allowed": allowed,
                "reason": reason
            }
        )
    
    def log_kb_conflict(
        self,
        session_id: str,
        user_role: str,
        chunks_involved: int,
        resolution: str
    ):
        """Log KB conflict resolution"""
        self.log_event(
            event_type=EventType.KB_CONFLICT_RESOLVED,
            level=LogLevel.INFO,
            session_id=session_id,
            user_role=user_role,
            message=f"Resolved KB conflict: {resolution}",
            metadata={
                "chunks_involved": chunks_involved,
                "resolution": resolution
            }
        )
    
    def log_error(
        self,
        session_id: str,
        user_role: str,
        message: str,
        error_type: str,
        error_message: str,
        stack_trace: Optional[str] = None
    ):
        """Log system errors (internal logging, not exposed to users)"""
        self.log_event(
            event_type="system_error",
            level=LogLevel.ERROR,
            session_id=session_id,
            user_role=user_role,
            message=message,
            metadata={
                "error_type": error_type,
                "error_message": error_message,
                "stack_trace": stack_trace[:1000] if stack_trace else None  # Truncate long stack traces
            }
        )


# Global logger instance
_structured_logger = None

def get_structured_logger() -> StructuredLogger:
    """Get global structured logger instance"""
    global _structured_logger
    if _structured_logger is None:
        _structured_logger = StructuredLogger()
    return _structured_logger

