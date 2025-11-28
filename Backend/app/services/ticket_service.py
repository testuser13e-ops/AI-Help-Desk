"""
Ticket service - manages support tickets
"""
from typing import Optional, List
from app.core.database import get_db
from app.models.database import Ticket, Conversation
from sqlalchemy.orm import Session
import uuid
from datetime import datetime
from contextlib import contextmanager


class TicketService:
    """Service for managing support tickets"""
    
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
    
    async def create_ticket(
        self,
        session_id: str,
        summary: str,
        description: str,
        user_role: str,
        tier: str,
        severity: str,
        context: Optional[dict] = None,
        category: Optional[str] = None
    ) -> Optional[Ticket]:
        """
        Create a new support ticket
        
        Returns existing ticket if one already exists for this conversation,
        or creates a new one if none exists.
        """
        with self._get_db() as db:
            # Get conversation if exists
            conversation = db.query(Conversation).filter(
                Conversation.session_id == session_id
            ).first()
            
            if conversation:
                # Check if ticket already exists for this conversation
                existing_ticket = db.query(Ticket).filter(
                    Ticket.conversation_id == conversation.id,
                    Ticket.status.in_(["New", "In Progress"])  # Only check open tickets
                ).order_by(Ticket.created_at.desc()).first()
                
                if existing_ticket:
                    # Return existing ticket instead of creating duplicate
                    return existing_ticket
            
            # Generate ticket ID
            ticket_id = f"INC-{uuid.uuid4().hex[:8].upper()}"
            
            ticket = Ticket(
                id=uuid.uuid4(),
                ticket_id=ticket_id,
                conversation_id=conversation.id if conversation else None,
                summary=summary,
                description=description,
                user_role=user_role,
                tier=tier,
                severity=severity,
                status="New",
                category=category,
                context=context or {},
                created_at=datetime.utcnow()
            )
            
            db.add(ticket)
            db.commit()
            db.refresh(ticket)
            
            return ticket
    
    async def get_ticket(self, ticket_id: str) -> Optional[Ticket]:
        """Get ticket by ID or ticket_id"""
        with self._get_db() as db:
            # Try by ticket_id first (human-readable)
            ticket = db.query(Ticket).filter(
                Ticket.ticket_id == ticket_id
            ).first()
            
            if ticket:
                return ticket
            
            # Try by UUID
            try:
                ticket = db.query(Ticket).filter(
                    Ticket.id == uuid.UUID(ticket_id)
                ).first()
            except ValueError:
                pass
            
            return ticket
    
    async def list_tickets(
        self,
        status: Optional[str] = None,
        tier: Optional[str] = None,
        limit: int = 50
    ) -> List[Ticket]:
        """List tickets with optional filters"""
        with self._get_db() as db:
            query = db.query(Ticket)
            
            if status:
                query = query.filter(Ticket.status == status)
            
            if tier:
                query = query.filter(Ticket.tier == tier)
            
            tickets = query.order_by(Ticket.created_at.desc()).limit(limit).all()
            
            return tickets

