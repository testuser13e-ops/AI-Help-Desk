"""
SQLAlchemy database models
"""
from sqlalchemy import Column, String, Integer, DateTime, Text, Boolean, Float, JSON, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from datetime import datetime
import uuid
from app.core.database import Base


class Conversation(Base):
    """Conversation session model"""
    __tablename__ = "conversations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(String, unique=True, index=True, nullable=False)
    user_role = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    tickets = relationship("Ticket", back_populates="conversation")


class Message(Base):
    """Individual message in a conversation"""
    __tablename__ = "messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False)
    role = Column(String, nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # AI response metadata
    confidence = Column(Float)
    tier = Column(String)
    severity = Column(String)
    kb_references = Column(JSON)  # List of KB document IDs
    guardrail_triggered = Column(Boolean, default=False)
    guardrail_reason = Column(Text)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")


class Ticket(Base):
    """Support ticket model"""
    __tablename__ = "tickets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(String, unique=True, index=True, nullable=False)  # Human-readable ID like INC-1234
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"))
    summary = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    user_role = Column(String, nullable=False)
    tier = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    status = Column(String, default="New")  # New, In Progress, Resolved, Closed
    category = Column(String, nullable=True)  # Issue category for analytics
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    context = Column(JSON)  # Additional context data
    
    # Relationships
    conversation = relationship("Conversation", back_populates="tickets")


class Metric(Base):
    """Analytics and metrics storage"""
    __tablename__ = "metrics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    metric_type = Column(String, nullable=False, index=True)  # e.g., 'deflection', 'guardrail', 'escalation'
    metric_name = Column(String, nullable=False)
    value = Column(Float, nullable=False)
    meta_data = Column(JSON, name='metadata')
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Index for time-series queries
    __table_args__ = (
        {'postgresql_partition_by': 'RANGE (timestamp)'} if False else {}  # Placeholder for partitioning
    )


class KBDocument(Base):
    """Knowledge Base document with vector embeddings"""
    __tablename__ = "kb_documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doc_id = Column(String, unique=True, index=True, nullable=False)  # KB document ID from frontmatter
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(384))  # Local embeddings (sentence-transformers) dimensions
    meta_data = Column(JSON, name='metadata')  # Frontmatter metadata (version, tags, etc.) - renamed to avoid SQLAlchemy conflict
    chunk_index = Column(Integer, default=0)  # For chunked documents
    parent_id = Column(String)  # Parent document ID for chunks
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # HNSW index for fast vector similarity search
    __table_args__ = (
        Index('idx_kb_documents_embedding', 'embedding', postgresql_using='hnsw', 
              postgresql_ops={'embedding': 'vector_cosine_ops'}),
    )

