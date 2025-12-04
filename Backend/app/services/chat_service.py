"""
Chat service - handles RAG pipeline and response generation
"""
from typing import Dict, List, Optional
from app.services.rag_service import RAGService
from app.services.llm_service import LLMService
from app.core.database import get_db
from app.models.database import Conversation, Message
from sqlalchemy.orm import Session
import uuid
from datetime import datetime
from contextlib import contextmanager


class ChatResult:
    """Chat processing result"""
    def __init__(
        self,
        answer: str,
        kb_references: List[Dict],
        confidence: float,
        conflict_explanation: Optional[str] = None
    ):
        self.answer = answer
        self.kb_references = kb_references
        self.confidence = confidence
        self.conflict_explanation = conflict_explanation


class ChatService:
    """Service for processing chat messages through RAG pipeline"""
    
    def __init__(self, db: Session = None):
        self.rag_service = RAGService()
        self.llm_service = LLMService()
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
    
    async def process_message(
        self,
        session_id: str,
        message: str,
        user_role: str,
        context: Dict
    ) -> ChatResult:
        """
        Process a user message through the RAG pipeline:
        1. Retrieve relevant KB chunks
        2. Generate grounded response
        3. Store conversation history
        """
        with self._get_db() as db:
            # Get or create conversation
            conversation = db.query(Conversation).filter(
                Conversation.session_id == session_id
            ).first()
            
            if not conversation:
                conversation = Conversation(
                    id=uuid.uuid4(),
                    session_id=session_id,
                    user_role=user_role
                )
                db.add(conversation)
                db.commit()
                db.refresh(conversation)
            
            # Store user message
            user_msg = Message(
                id=uuid.uuid4(),
                conversation_id=conversation.id,
                role="user",
                content=message,
                timestamp=datetime.utcnow()
            )
            db.add(user_msg)
            db.commit()
            
            # Retrieve relevant KB chunks (with conflict resolution and role-based filtering)
            kb_chunks = await self.rag_service.retrieve(message, context, limit=5, user_role=user_role)
            
            # Get conversation history for context
            recent_messages = db.query(Message).filter(
                Message.conversation_id == conversation.id
            ).order_by(Message.timestamp.desc()).limit(10).all()
            
            conversation_history = [
                {"role": msg.role, "content": msg.content}
                for msg in reversed(recent_messages)
            ]
            
            # Generate response using LLM with KB context
            response = await self.llm_service.generate_response(
                user_message=message,
                kb_chunks=kb_chunks,
                conversation_history=conversation_history,
                user_role=user_role,
                context=context
            )
            
            # Store assistant message
            # CRITICAL: Store failure_tracking in message context so it persists
            message_context = {}
            if "failure_tracking" in context and context.get("failure_tracking"):
                message_context["failure_tracking"] = context["failure_tracking"]
            
            assistant_msg = Message(
                id=uuid.uuid4(),
                conversation_id=conversation.id,
                role="assistant",
                content=response["answer"],
                confidence=response["confidence"],
                kb_references=[ref["id"] for ref in response["kb_references"]],
                timestamp=datetime.utcnow()
            )
            # Store context in message if Message model has context field
            # For now, we'll store it in ticket context when ticket is created
            db.add(assistant_msg)
            db.commit()
            
            return ChatResult(
                answer=response["answer"],
                kb_references=response["kb_references"],
                confidence=response["confidence"],
                conflict_explanation=response.get("conflict_explanation")
            )
    
    async def get_conversation_history(self, session_id: str) -> List[Dict]:
        """Get conversation history for a session"""
        with self._get_db() as db:
            conversation = db.query(Conversation).filter(
                Conversation.session_id == session_id
            ).first()
            
            if not conversation:
                return []
            
            messages = db.query(Message).filter(
                Message.conversation_id == conversation.id
            ).order_by(Message.timestamp.desc()).limit(10).all()
            
            return [
                {"role": msg.role, "content": msg.content}
                for msg in reversed(messages)
            ]
    
    async def get_initial_kb_retrieval(self, session_id: str, message: str, context: Dict) -> Dict:
        """Do initial KB retrieval for clarification check (lightweight)"""
        # Don't pass user_role for initial retrieval (it's optional and not needed for clarification check)
        kb_chunks = await self.rag_service.retrieve(message, context, limit=3, user_role=None)
        
        # Calculate initial confidence
        if kb_chunks:
            avg_score = sum(chunk.get("score", 0) for chunk in kb_chunks) / len(kb_chunks)
            confidence = min(avg_score * 1.2, 0.95)
        else:
            confidence = 0.3
        
        return {
            "kb_references": [
                {"id": chunk["id"], "title": chunk["title"]}
                for chunk in kb_chunks
            ],
            "confidence": confidence
        }

