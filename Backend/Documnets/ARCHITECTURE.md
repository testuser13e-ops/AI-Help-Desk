# System Architecture

## Overview

The AI Help Desk Platform is a RAG (Retrieval-Augmented Generation) based system designed to provide intelligent support assistance using a local knowledge base. The system is built with FastAPI (Python) backend and React frontend, using PostgreSQL with pgvector for vector storage.

**Key Features**:
- **Zero-Hallucination Enforcement**: 100% KB-grounded responses, no invented commands/URLs/file paths
- **Deterministic Behavior**: Temperature=0.0, deterministic cache for tier/escalation decisions
- **Comprehensive Guardrails**: Security and policy enforcement with paraphrasing detection
- **Intelligent Clarification**: Ambiguous query detection, missing context handling, multi-step workflows
- **Failure Tracking**: Repeated failure detection and automatic escalation after 2+ failures
- **KB Conflict Resolution**: Version override, deprecated content filtering, conflict explanations
- **Error Handling & Fail-Safes**: KB-only fallback, offline mode, graceful degradation
- **Complete Auditability**: Structured logging, explainable decisions, predictable behavior

**Key Features**:
- Zero-hallucination enforcement (100% KB-grounded responses)
- Deterministic behavior (temperature=0.0, deterministic cache)
- Comprehensive guardrails (security and policy enforcement)
- Intelligent clarification (ambiguous query detection)
- Failure tracking (repeated failure escalation)
- KB conflict resolution (version override, deprecated content filtering)
- Error handling & fail-safes (KB-only fallback, offline mode)
- Complete auditability (structured logging, explainable decisions)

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
   - Enforces security policies and prohibited actions
   - Blocks unsafe requests (host access, kernel edits, logging disable, destructive resets, OS-level commands)
   - Detects paraphrased or adversarial phrasing
   - Always triggers escalation or ticket creation when required
   - Ensures blocked queries never reach the LLM
   - Prevents sensitive system data exposure
   - Role-based bypass logic (admin, support_engineer)

6. **TierService** (`app/services/tier_service.py`)
   - Classifies tickets into tiers (TIER_0 to TIER_3)
   - Determines severity (LOW, MEDIUM, HIGH, CRITICAL)
   - Decides escalation requirements
   - Ensures correct classification for all 12 workflows
   - Prevents escalation suppression by users
   - Auto-creates tickets for HIGH/CRITICAL issues
   - Handles ambiguous issues with correct tier/severity mapping

7. **ClarificationService** (`app/services/clarification_service.py`)
   - Detects ambiguous queries and missing context
   - Asks clarifying questions (environment, browser, OS, module)
   - Extracts context from user answers
   - Handles multi-step workflows with context tracking
   - Prioritizes wrong environment/toolset queries for clarification
   - Works end-to-end, not just in unit tests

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
    - `FailureTrackingService` - Tracks repeated failures for same issue, triggers escalation after 2+ failures
    - `DeterministicCache` - Caches tier/escalation decisions for identical inputs, ensures consistency
    - `StructuredLogger` - JSON-formatted logging for auditability
    - `KBValidationService` - Validates KB completeness and workflow coverage (all 12 workflows)
    - `KBCompletenessValidator` - Validates workflow coverage, version override, conflict resolution
    - `KBAccuracyValidator` - Validates zero hallucination, grounding, determinism, system-level blocking
    - `HallucinationValidator` - Ensures responses are 100% grounded in KB, sanitizes hallucinated content
    - `ErrorHandlingService` - Provides fail-safe behavior, KB-only fallback, offline mode support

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
   - Enhanced with paraphrasing detection
   - Blocked queries never reach the LLM
   - Automatic ticket creation for security events
2. **Adversarial Detection**: Detects jailbreak attempts
3. **RBAC**: Role-based access control for KB and features
4. **Structured Logging**: All events logged for audit
5. **No External Calls**: Local models prevent data leakage
6. **Hallucination Prevention**: Validates all responses are 100% grounded in KB
7. **Zero-Hallucination Enforcement**: Blocks hallucinated commands, URLs, and file paths

## Scalability Considerations

1. **Database**: PostgreSQL with connection pooling
2. **Vector Search**: HNSW index for fast similarity search
3. **Caching**: Deterministic cache for consistent responses
4. **Async Operations**: All services use async/await
5. **Provider Abstraction**: Easy to swap LLM/embedding providers

## Determinism & Consistency

1. **Zero Temperature**: LLM uses temperature=0.0 for full determinism (no randomness)
2. **Deterministic Cache**: Caches tier/escalation decisions for identical inputs (1 hour TTL)
3. **Consistent Responses**: Same input + context always produces same output
4. **No Randomness**: All LLM settings configured for determinism
5. **Deterministic Tier/Severity Routing**: Keyword-based classification ensures consistency
6. **Deterministic Escalation**: Rule-based escalation logic (no ML randomness)

## Error Handling & Fail-Safes

1. **LLM Fallback**: KB-only mode when LLM unavailable (automatic after 3 failures)
2. **Vector DB Fallback**: Graceful degradation on database errors (returns empty results)
3. **Embedding Fallback**: Keyword-based search when embeddings fail
4. **Exception Sanitization**: Never exposes internal error details to users
5. **Offline Mode**: Supports air-gapped deployments (no internet required)
6. **System Error Escalation**: All system errors automatically escalate (HIGH severity)
7. **Timeout Handling**: Consistent timeout and fallback behavior
8. **Error Logging**: Full error details logged internally for debugging (not exposed to users)

## KB Validation & Completeness

1. **Workflow Coverage**: Validates all 12 Army workflows are covered
2. **Version Override**: Ensures newer KB versions override older ones
3. **Conflict Resolution**: Resolves conflicts between KB documents
4. **Consistency Checks**: Validates no conflicting information
5. **API Endpoints**: 
   - `/api/kb/validate` - KB validation
   - `/api/kb/consistency` - Consistency checks
   - `/api/accuracy/*` - KB accuracy validation (zero hallucination, grounding, determinism)
   - `/api/completeness/*` - KB completeness validation (workflow coverage, version override, conflict resolution)

## Documentation & Transparency

1. **Architecture Documentation**: Complete system architecture with all subsystems
2. **Routing Rules**: Complete documentation of all routing, classification, and escalation rules
3. **Evaluator Scenarios**: Expected system behavior for all 12 workflows and common scenarios
4. **Auditability**: All decisions logged with structured logging
5. **Explainability**: All responses include tier, severity, escalation reasoning
6. **Predictability**: All rules are deterministic and clearly defined

See:
- `ROUTING_RULES.md` - Complete routing, classification, and escalation rules
- `EVALUATOR_SCENARIOS.md` - Expected system behavior for all workflows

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

