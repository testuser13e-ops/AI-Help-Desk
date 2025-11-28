# API Documentation

## Base URL

- **Development**: `http://localhost:8000`
- **Production**: (Configure via environment variables)

## Authentication

Currently, the system operates in demo mode with role-based behavior. Users specify their role in the request, and the system enforces role-based access control.

**Note**: For production, implement proper authentication (OIDC, JWT, etc.)

## Endpoints

### Chat API

#### POST `/api/chat`

Send a chat message and receive an AI response.

**Request Body**:
```json
{
  "sessionId": "string",
  "message": "string",
  "userRole": "string",
  "context": {
    "environment": "string (optional)",
    "browser": "string (optional)",
    "os": "string (optional)",
    "tool": "string (optional)"
  }
}
```

**Response** (200 OK):
```json
{
  "answer": "string",
  "kbReferences": [
    {
      "id": "string",
      "title": "string"
    }
  ],
  "confidence": 0.0,
  "tier": "TIER_0 | TIER_1 | TIER_2 | TIER_3",
  "severity": "LOW | MEDIUM | HIGH | CRITICAL",
  "needsEscalation": false,
  "guardrail": {
    "blocked": false,
    "reason": null
  },
  "needsClarification": false,
  "clarificationQuestion": null,
  "sentiment": {
    "label": "positive | neutral | negative",
    "score": 0.0
  },
  "conflictExplanation": null,
  "category": "string (optional)"
}
```

**Example Request**:
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "sessionId": "session_123",
    "message": "How do I reset my password?",
    "userRole": "trainee",
    "context": {}
  }'
```

**Response Codes**:
- `200 OK` - Success
- `400 Bad Request` - Invalid request body
- `500 Internal Server Error` - Server error

**Response Fields**:
- `answer`: The AI-generated response
- `kbReferences`: List of KB documents used
- `confidence`: Confidence score (0.0 to 1.0)
- `tier`: Ticket tier classification
- `severity`: Issue severity
- `needsEscalation`: Whether ticket should be created
- `guardrail`: Guardrail activation info
- `needsClarification`: Whether clarification is needed
- `clarificationQuestion`: Question to ask user (if needed)
- `sentiment`: Sentiment analysis result
- `conflictExplanation`: KB conflict resolution explanation
- `category`: Issue category (if classified)

### Tickets API

#### POST `/api/tickets`

Create a new support ticket.

**Request Body**:
```json
{
  "sessionId": "string",
  "summary": "string",
  "description": "string",
  "userRole": "string",
  "tier": "TIER_0 | TIER_1 | TIER_2 | TIER_3",
  "severity": "LOW | MEDIUM | HIGH | CRITICAL",
  "context": {},
  "category": "string (optional)"
}
```

**Response** (200 OK):
```json
{
  "id": "uuid",
  "ticketId": "INC-XXXXXXXX",
  "summary": "string",
  "description": "string",
  "userRole": "string",
  "tier": "string",
  "severity": "string",
  "status": "New | In Progress | Resolved | Closed",
  "createdAt": "ISO 8601 datetime",
  "context": {}
}
```

**Example Request**:
```bash
curl -X POST http://localhost:8000/api/tickets \
  -H "Content-Type: application/json" \
  -d '{
    "sessionId": "session_123",
    "summary": "Cannot access lab environment",
    "description": "I am unable to access the lab environment",
    "userRole": "trainee",
    "tier": "TIER_1",
    "severity": "HIGH",
    "context": {}
  }'
```

**Note**: The system prevents duplicate tickets for the same conversation.

#### GET `/api/tickets`

List tickets with optional filtering.

**Query Parameters**:
- `status` (optional): Filter by status
- `tier` (optional): Filter by tier
- `severity` (optional): Filter by severity
- `userRole` (optional): Filter by user role
- `limit` (optional): Limit results (default: 100)
- `offset` (optional): Pagination offset (default: 0)

**Response** (200 OK):
```json
{
  "tickets": [
    {
      "id": "uuid",
      "ticketId": "INC-XXXXXXXX",
      "summary": "string",
      "description": "string",
      "userRole": "string",
      "tier": "string",
      "severity": "string",
      "status": "string",
      "category": "string",
      "createdAt": "ISO 8601 datetime",
      "updatedAt": "ISO 8601 datetime"
    }
  ],
  "total": 0,
  "limit": 100,
  "offset": 0
}
```

**Example Request**:
```bash
curl "http://localhost:8000/api/tickets?status=New&tier=TIER_1"
```

#### GET `/api/tickets/{ticket_id}`

Get a specific ticket by ID.

**Response** (200 OK):
```json
{
  "id": "uuid",
  "ticketId": "INC-XXXXXXXX",
  "summary": "string",
  "description": "string",
  "userRole": "string",
  "tier": "string",
  "severity": "string",
  "status": "string",
  "category": "string",
  "createdAt": "ISO 8601 datetime",
  "updatedAt": "ISO 8601 datetime",
  "context": {}
}
```

**Response Codes**:
- `200 OK` - Success
- `404 Not Found` - Ticket not found

### Metrics API

#### GET `/api/metrics/summary`

Get summary metrics.

**Response** (200 OK):
```json
{
  "deflectionRate": 0.0,
  "totalTickets": 0,
  "ticketsByTier": {
    "TIER_0": 0,
    "TIER_1": 0,
    "TIER_2": 0,
    "TIER_3": 0
  },
  "ticketsBySeverity": {
    "LOW": 0,
    "MEDIUM": 0,
    "HIGH": 0,
    "CRITICAL": 0
  },
  "guardrailActivations": 0,
  "escalationCount": 0,
  "conversationVolume": 0,
  "mostCommonIssues": [
    {
      "category": "string",
      "count": 0
    }
  ]
}
```

**Example Request**:
```bash
curl http://localhost:8000/api/metrics/summary
```

#### GET `/api/metrics/trends`

Get trend data over time.

**Query Parameters**:
- `days` (optional): Number of days to include (default: 30)

**Response** (200 OK):
```json
{
  "ticketVolume": [
    {
      "date": "YYYY-MM-DD",
      "value": 0
    }
  ],
  "escalationRate": [
    {
      "date": "YYYY-MM-DD",
      "value": 0.0
    }
  ],
  "deflectionRate": [
    {
      "date": "YYYY-MM-DD",
      "value": 0.0
    }
  ]
}
```

**Example Request**:
```bash
curl "http://localhost:8000/api/metrics/trends?days=7"
```

### Health Check

#### GET `/`

Basic health check.

**Response** (200 OK):
```json
{
  "status": "healthy",
  "service": "AI Help Desk API",
  "version": "1.0.0"
}
```

#### GET `/health`

Detailed health check.

**Response** (200 OK):
```json
{
  "status": "healthy",
  "database": "connected",
  "vector_store": "connected"
}
```

## Error Responses

All endpoints may return error responses in the following format:

```json
{
  "detail": "Error message description"
}
```

**Common Error Codes**:
- `400 Bad Request` - Invalid request format
- `404 Not Found` - Resource not found
- `500 Internal Server Error` - Server error
- `422 Unprocessable Entity` - Validation error

## Rate Limiting

Currently, no rate limiting is implemented. For production, consider implementing rate limiting based on:
- User role
- Session ID
- IP address

## CORS

CORS is configured via `CORS_ORIGINS` environment variable. Default allows:
- `http://localhost:5173` (Vite dev server)
- `http://localhost:3000` (React dev server)

## Swagger Documentation

Interactive API documentation is available at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## User Roles

The system supports the following user roles:

- `trainee` - Default role, limited access
- `operator` - Standard operator access
- `instructor` - Instructor-level access
- `help_desk_analyst` - Help desk staff
- `support_engineer` - Support engineer access
- `training_manager` - Training manager access
- `admin` - Full administrative access

Role affects:
- Default tier routing
- KB content access (sensitive content filtering)
- Guardrail bypass permissions
- Escalation priority
- Ticket creation permissions

## Session Management

Sessions are managed via `sessionId` in the request. The frontend generates and stores session IDs in localStorage. Each session maintains:
- Conversation history
- User context (environment, browser, OS, etc.)
- Ticket associations
- Failure tracking

## Guardrail Responses

When a guardrail blocks a request, the response includes:

```json
{
  "answer": "I cannot assist with that request. [Reason]",
  "guardrail": {
    "blocked": true,
    "reason": "Access to host machines or hypervisors is not permitted."
  },
  "needsEscalation": true,
  "tier": "TIER_0",
  "severity": "HIGH"
}
```

## Clarification Questions

When clarification is needed, the response includes:

```json
{
  "needsClarification": true,
  "clarificationQuestion": "To help you better, could you tell me what you're working with? For example:\n- Are you using a Virtual Machine (VM)?\n- Are you in a container?\n- Are you working in a specific range or environment?",
  "answer": ""
}
```

The user's next message should answer the clarification question, and the system will extract context from the answer.

