# System Architecture

## Overview

The AI Help Desk Platform is a RAG (Retrieval-Augmented Generation) based system designed to provide intelligent support assistance using a local knowledge base. The system is built with FastAPI (Python) backend and React frontend, using PostgreSQL with pgvector for vector storage.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND LAYER                           │
│  React Application (dsai-help-desk-main)                       │
│  - Chat Interface                                                │
│  - Ticket Management                                             │
│  - Analytics Dashboard                                           │
└──────────────────────────┬──────────────────────────────────────┘
                            │ HTTPS/REST API
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                         API LAYER                                │
│  FastAPI Application (Backend/app/main.py)                      │
│  - /api/chat - Chat endpoints                                    │
│  - /api/tickets - Ticket management                              │
│  - /api/metrics - Analytics endpoints                           │
└──────────────────────────┬──────────────────────────────────────┘
                            │
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                      SERVICE LAYER                               │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Chat Service                                            │   │
│  │  - Orchestrates chat flow                                │   │
│  │  - Manages conversation context                          │   │
│  └──────────────┬──────────────────────────────────────────┘   │
│                 │                                                 │
│  ┌──────────────▼──────────────────────────────────────────┐   │
│  │  RAG Service                                             │   │
│  │  - KB retrieval via Vector Store                         │   │
│  │  - Conflict resolution                                   │   │
│  │  - Role-based filtering                                  │   │
│  └──────────────┬──────────────────────────────────────────┘   │
│                 │                                                 │
│  ┌──────────────▼──────────────────────────────────────────┐   │
│  │  LLM Service                                             │   │
│  │  - Provider abstraction (OpenAI/Local/Template)          │   │
│  │  - Response generation                                   │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Guardrail Service                                      │   │
│  │  - Content filtering                                    │   │
│  │  - Security policy enforcement                          │   │
│  │  - Role-based bypass logic                              │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Tier Service                                           │   │
│  │  - Ticket classification                                │   │
│  │  - Escalation logic                                     │   │
│  │  - Severity assessment                                  │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Supporting Services                                    │   │
│  │  - Clarification Service                                 │   │
│  │  - Sentiment Analysis                                   │   │
│  │  - Adversarial Detection                                 │   │
│  │  - Issue Categorization                                 │   │
│  │  - Failure Tracking                                     │   │
│  │  - Role Service (RBAC)                                   │   │
│  └──────────────────────────────────────────────────────────┘   │
└──────────────────────────┬──────────────────────────────────────┘
                            │
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                      DATA LAYER                                  │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  PostgreSQL Database                                    │   │
│  │  - Conversations                                        │   │
│  │  - Messages                                             │   │
│  │  - Tickets                                              │   │
│  │  - Metrics                                              │   │
│  │  - KB Documents (with pgvector)                         │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Vector Store (pgvector)                                │   │
│  │  - Embeddings (384 dimensions for local models)        │   │
│  │  - HNSW index for similarity search                     │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Knowledge Base (Markdown Files)                        │   │
│  │  - Stored in /kb directory                              │   │
│  │  - Ingested via ingest_kb.py script                    │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### Frontend Layer

**Technology**: React with Material-UI

**Components**:
- `AIChatPanel.jsx` - Main chat interface
- `AnalyticsPage.jsx` - Analytics dashboard
- `TicketList.jsx` - Ticket management
- `api.js` - API service layer

**Key Features**:
- Real-time chat interface
- Session management via localStorage
- Ticket creation and tracking
- Analytics visualization

### API Layer

**Technology**: FastAPI (Python)

**Endpoints**:
- `/api/chat` - Chat interactions
- `/api/tickets` - Ticket CRUD operations
- `/api/metrics` - Analytics data

**Middleware**:
- CORS middleware for cross-origin requests
- Request/response logging

### Service Layer

#### Core Services

1. **ChatService** (`app/services/chat_service.py`)
   - Orchestrates the complete chat flow
   - Manages conversation persistence
   - Coordinates between RAG, LLM, and other services

2. **RAGService** (`app/services/rag_service.py`)
   - Retrieves relevant KB chunks using vector similarity
   - Resolves conflicts between multiple KB versions
   - Filters content based on user role

3. **LLMService** (`app/services/llm_service.py`)
   - Abstracted provider interface
   - Supports OpenAI, Local (Ollama), and Template providers
   - Generates grounded responses from KB context

4. **VectorStore** (`app/services/vector_store.py`)
   - Manages vector embeddings in PostgreSQL
   - Performs cosine similarity search
   - Handles document ingestion

#### Supporting Services

5. **GuardrailService** (`app/services/guardrail_service.py`)
   - Enforces security policies
   - Blocks unsafe requests (host access, logging disable, etc.)
   - Role-based bypass logic

6. **TierService** (`app/services/tier_service.py`)
   - Classifies tickets into tiers (TIER_0 to TIER_3)
   - Determines severity (LOW, MEDIUM, HIGH, CRITICAL)
   - Decides escalation requirements

7. **ClarificationService** (`app/services/clarification_service.py`)
   - Detects ambiguous queries
   - Asks clarifying questions (environment, browser, OS)
   - Extracts context from user answers

8. **RoleService** (`app/services/role_service.py`)
   - Implements RBAC (Role-Based Access Control)
   - Defines role hierarchy and permissions
   - Filters KB access based on role

9. **KBConflictResolver** (`app/services/kb_conflict_resolver.py`)
   - Detects conflicts between KB documents
   - Prioritizes newer versions
   - Filters deprecated content
   - Generates conflict explanations

10. **Other Services**:
    - `SentimentService` - Analyzes user message sentiment
    - `AdversarialDetectionService` - Detects jailbreak attempts
    - `IssueCategorizationService` - Categorizes tickets
    - `FailureTrackingService` - Tracks repeated failures
    - `DeterministicCache` - Caches responses for consistency
    - `StructuredLogger` - JSON-formatted logging

### Data Layer

#### PostgreSQL Database

**Tables**:
- `conversations` - Chat sessions
- `messages` - Individual messages in conversations
- `tickets` - Support tickets
- `metrics` - Analytics data
- `kb_documents` - KB documents with vector embeddings

**Extensions**:
- `pgvector` - Vector similarity search

#### Vector Storage

- **Embedding Model**: `all-MiniLM-L6-v2` (384 dimensions) for local models
- **Index Type**: HNSW (Hierarchical Navigable Small World)
- **Similarity Metric**: Cosine distance

#### Knowledge Base

- **Format**: Markdown files with frontmatter metadata
- **Location**: `/kb` directory
- **Ingestion**: Python script (`scripts/ingest_kb.py`)
- **Metadata**: Version, deprecated status, tags, last_updated

## Data Flow

### Chat Request Flow

1. **User sends message** → Frontend (`AIChatPanel.jsx`)
2. **API call** → `/api/chat` endpoint
3. **Adversarial detection** → `AdversarialDetectionService`
4. **Guardrail check** → `GuardrailService`
5. **KB retrieval** → `RAGService` → `VectorStore`
6. **Conflict resolution** → `KBConflictResolver`
7. **Role filtering** → `RoleService`
8. **Response generation** → `LLMService`
9. **Tier classification** → `TierService`
10. **Clarification check** → `ClarificationService`
11. **Sentiment analysis** → `SentimentService`
12. **Issue categorization** → `IssueCategorizationService`
13. **Response returned** → Frontend displays answer

### Ticket Creation Flow

1. **Escalation detected** → `TierService.should_escalate()`
2. **Ticket creation** → `TicketService.create_ticket()`
3. **Duplicate check** → Prevents multiple tickets per conversation
4. **Database storage** → `tickets` table
5. **Frontend notification** → User sees ticket ID

## Provider Abstraction

The system uses a provider abstraction pattern for LLM and embedding services:

### LLM Providers

- **OpenAI Provider** (`llm_providers/openai_provider.py`)
  - Uses OpenAI API
  - Requires `OPENAI_API_KEY`

- **Local Provider** (`llm_providers/local_provider.py`)
  - Uses Ollama or similar local LLM
  - Configured via `LOCAL_LLM_URL`

- **Template Provider** (`llm_providers/template_provider.py`)
  - Rule-based responses without LLM
  - Prioritizes KB content
  - Filters deprecated content

### Embedding Providers

- **OpenAI Provider** (`embedding_providers/openai_provider.py`)
  - Uses `text-embedding-3-small` (1536 dimensions)

- **Local Provider** (`embedding_providers/local_provider.py`)
  - Uses `sentence-transformers`
  - Model: `all-MiniLM-L6-v2` (384 dimensions)

## Security Features

1. **Guardrails**: Blocks unsafe requests (host access, logging disable, etc.)
2. **Adversarial Detection**: Detects jailbreak attempts
3. **RBAC**: Role-based access control for KB and features
4. **Structured Logging**: All events logged for audit
5. **No External Calls**: Local models prevent data leakage

## Scalability Considerations

1. **Database**: PostgreSQL with connection pooling
2. **Vector Search**: HNSW index for fast similarity search
3. **Caching**: Deterministic cache for consistent responses
4. **Async Operations**: All services use async/await
5. **Provider Abstraction**: Easy to swap LLM/embedding providers

## Technology Stack

- **Backend**: Python 3.9+, FastAPI, SQLAlchemy, pgvector
- **Frontend**: React, Material-UI, Chart.js
- **Database**: PostgreSQL 14+ with pgvector extension
- **Vector Search**: pgvector with HNSW index
- **Embeddings**: sentence-transformers (local) or OpenAI
- **LLM**: Template-based (default), Ollama (optional), OpenAI (optional)

## Configuration

All configuration is managed via environment variables (`.env` file):

- Database connection
- LLM/Embedding provider selection
- CORS origins
- Local model URLs
- API keys (if using OpenAI)

See `app/core/config.py` for all available settings.

