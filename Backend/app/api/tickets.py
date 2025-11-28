"""
Ticket API endpoints
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid
from app.services.ticket_service import TicketService

router = APIRouter()


class TicketCreateRequest(BaseModel):
    """Ticket creation request"""
    sessionId: str
    summary: str
    description: str
    userRole: str
    tier: str
    severity: str
    context: Optional[dict] = None


class TicketResponse(BaseModel):
    """Ticket response model"""
    id: str
    ticketId: str
    summary: str
    description: str
    userRole: str
    tier: str
    severity: str
    status: str
    createdAt: datetime
    context: Optional[dict] = None


def get_ticket_service():
    return TicketService()


@router.post("", response_model=TicketResponse)
async def create_ticket(
    request: TicketCreateRequest,
    ticket_service: TicketService = Depends(get_ticket_service)
):
    """Create a new support ticket"""
    try:
        # Extract category from context if available
        category = request.context.get("category") if request.context else None
        
        ticket = await ticket_service.create_ticket(
            session_id=request.sessionId,
            summary=request.summary,
            description=request.description,
            user_role=request.userRole,
            tier=request.tier,
            severity=request.severity,
            context=request.context,
            category=category
        )
        
        # Log ticket creation
        from app.services.structured_logging import get_structured_logger, EventType, LogLevel
        logger = get_structured_logger()
        logger.log_ticket_created(
            session_id=request.sessionId,
            user_role=request.userRole,
            ticket_id=ticket.ticket_id,
            tier=ticket.tier,
            severity=ticket.severity
        )
        
        return TicketResponse(
            id=str(ticket.id),
            ticketId=ticket.ticket_id,
            summary=ticket.summary,
            description=ticket.description,
            userRole=ticket.user_role,
            tier=ticket.tier,
            severity=ticket.severity,
            status=ticket.status,
            createdAt=ticket.created_at,
            context=ticket.context
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating ticket: {str(e)}")


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(
    ticket_id: str,
    ticket_service: TicketService = Depends(get_ticket_service)
):
    """Get ticket by ID"""
    try:
        ticket = await ticket_service.get_ticket(ticket_id)
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        
        return TicketResponse(
            id=str(ticket.id),
            ticketId=ticket.ticket_id,
            summary=ticket.summary,
            description=ticket.description,
            userRole=ticket.user_role,
            tier=ticket.tier,
            severity=ticket.severity,
            status=ticket.status,
            createdAt=ticket.created_at,
            context=ticket.context
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving ticket: {str(e)}")


@router.get("", response_model=List[TicketResponse])
async def list_tickets(
    status: Optional[str] = None,
    tier: Optional[str] = None,
    limit: int = 50,
    ticket_service: TicketService = Depends(get_ticket_service)
):
    """List tickets with optional filters"""
    try:
        tickets = await ticket_service.list_tickets(
            status=status,
            tier=tier,
            limit=limit
        )
        
        return [
            TicketResponse(
                id=str(t.id),
                ticketId=t.ticket_id,
                summary=t.summary,
                description=t.description,
                userRole=t.user_role,
                tier=t.tier,
                severity=t.severity,
                status=t.status,
                createdAt=t.created_at,
                context=t.context
            )
            for t in tickets
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing tickets: {str(e)}")

