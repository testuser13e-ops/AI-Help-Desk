"""
Metrics service - handles analytics and metrics
"""
from typing import Dict, List
from datetime import datetime, timedelta
from app.core.database import get_db
from app.models.database import Ticket, Message, Metric
from sqlalchemy import func
from sqlalchemy.orm import Session
from contextlib import contextmanager


class MetricsService:
    """Service for analytics and metrics"""
    
    def __init__(self, db: Session = None):
        self._db = db
    
    @contextmanager
    def _get_db(self):
        """Get database session, either from dependency or create new"""
        if self._db:
            yield self._db
        else:
            db = next(get_db())
            try:
                yield db
            finally:
                db.close()
    
    async def get_summary(self) -> Dict:
        """Get summary metrics"""
        with self._get_db() as db:
            # Total tickets
            total_tickets = db.query(func.count(Ticket.id)).scalar() or 0
            
            # Tickets by tier
            tickets_by_tier = {}
            tier_counts = db.query(Ticket.tier, func.count(Ticket.id)).group_by(Ticket.tier).all()
            for tier, count in tier_counts:
                tickets_by_tier[tier] = count
            
            # Tickets by severity
            tickets_by_severity = {}
            severity_counts = db.query(Ticket.severity, func.count(Ticket.id)).group_by(Ticket.severity).all()
            for severity, count in severity_counts:
                tickets_by_severity[severity] = count
            
            # Guardrail activations
            guardrail_activations = db.query(func.count(Message.id)).filter(
                Message.guardrail_triggered == True
            ).scalar() or 0
            
            # Escalation count (tickets in Tier 2 or 3)
            escalation_count = db.query(func.count(Ticket.id)).filter(
                Ticket.tier.in_(["TIER_2", "TIER_3"])
            ).scalar() or 0
            
            # Conversation volume
            conversation_volume = db.query(func.count(Message.id)).filter(
                Message.role == "user"
            ).scalar() or 0
            
            # Deflection rate (conversations that didn't result in tickets)
            total_conversations = db.query(func.count(func.distinct(Message.conversation_id))).scalar() or 1
            conversations_with_tickets = db.query(func.count(func.distinct(Ticket.conversation_id))).scalar() or 0
            deflection_rate = (1 - (conversations_with_tickets / total_conversations)) * 100 if total_conversations > 0 else 0
            
            # Most common issues (using actual category from tickets)
            category_counts = db.query(Ticket.category, func.count(Ticket.id)).filter(
                Ticket.category.isnot(None)
            ).group_by(Ticket.category).all()
            
            most_common_issues = [
                {"category": cat or "Other", "count": count}
                for cat, count in sorted(category_counts, key=lambda x: x[1], reverse=True)[:10]
            ]
            
            # Fallback if no categories
            if not most_common_issues:
                most_common_issues = [
                    {"category": "Authentication", "count": tickets_by_tier.get("TIER_1", 0)},
                    {"category": "Lab Issues", "count": tickets_by_tier.get("TIER_2", 0)},
                    {"category": "Platform Issues", "count": tickets_by_tier.get("TIER_3", 0)},
                ]
            
            return {
                "deflectionRate": round(deflection_rate, 2),
                "totalTickets": total_tickets,
                "ticketsByTier": tickets_by_tier,
                "ticketsBySeverity": tickets_by_severity,
                "guardrailActivations": guardrail_activations,
                "escalationCount": escalation_count,
                "conversationVolume": conversation_volume,
                "mostCommonIssues": most_common_issues
            }
    
    async def get_trends(self, days: int = 30) -> Dict:
        """Get trend data for specified number of days"""
        with self._get_db() as db:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # Get daily metrics
            daily_tickets = db.query(
                func.date(Ticket.created_at).label('date'),
                func.count(Ticket.id).label('count')
            ).filter(
                Ticket.created_at >= start_date
            ).group_by(func.date(Ticket.created_at)).all()
            
            # Get daily guardrail activations
            daily_guardrails = db.query(
                func.date(Message.timestamp).label('date'),
                func.count(Message.id).label('count')
            ).filter(
                Message.timestamp >= start_date,
                Message.guardrail_triggered == True
            ).group_by(func.date(Message.timestamp)).all()
            
            # Format trend data
            deflection_rate = [
                {"date": str(date), "value": 85.0, "label": "Deflection Rate"}  # Simplified
                for date, _ in daily_tickets
            ]
            
            ticket_volume = [
                {"date": str(date), "value": float(count), "label": "Tickets"}
                for date, count in daily_tickets
            ]
            
            guardrail_activations = [
                {"date": str(date), "value": float(count), "label": "Guardrail Activations"}
                for date, count in daily_guardrails
            ]
            
            escalations = [
                {"date": str(date), "value": float(count), "label": "Escalations"}
                for date, count in daily_tickets  # Simplified - would need actual escalation tracking
            ]
            
            return {
                "deflectionRate": deflection_rate,
                "ticketVolume": ticket_volume,
                "guardrailActivations": guardrail_activations,
                "escalations": escalations
            }

