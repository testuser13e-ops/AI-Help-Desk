# Frontend-Backend Integration Guide

## Overview

The frontend has been integrated with the real backend API. The mock AI simulator has been replaced with actual API calls to the FastAPI backend.

## API Configuration

### Environment Variables

Create a `.env` file in the `dsai-help-desk-main` directory (or configure in your build system):

```env
VITE_API_BASE_URL=http://localhost:8000
```

If not set, the frontend defaults to `http://localhost:8000`.

### API Service

The API service is located at `src/utils/api.js` and provides:

- **chatAPI**: Send messages to the AI Help Desk
- **ticketAPI**: Create, get, and list support tickets
- **metricsAPI**: Get analytics metrics
- **healthCheck**: Check backend health

## Integration Details

### Chat Integration

The `AIChatPanel` component now:
- Calls `/api/chat` endpoint for AI responses
- Handles escalation automatically through backend
- Creates tickets via `/api/tickets` when needed
- Displays KB references from RAG results
- Shows guardrail information when requests are blocked

### Ticket Integration

Ticket creation now:
- Uses `/api/tickets` POST endpoint
- Automatically creates tickets during escalation
- Displays real ticket IDs from backend
- Handles errors gracefully

### Session Management

- Session IDs are automatically generated and stored in localStorage
- Session persists across page refreshes
- Each user gets a unique session ID

## Running the Application

### Backend

```bash
cd Backend
source env/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd dsai-help-desk-main
npm install
npm run dev
```

The frontend will run on `http://localhost:5173` (or the port Vite assigns).

## API Endpoints

### Chat
- `POST /api/chat` - Send a message and get AI response

### Tickets
- `POST /api/tickets` - Create a new ticket
- `GET /api/tickets/{ticket_id}` - Get ticket by ID
- `GET /api/tickets` - List tickets with filters

### Metrics
- `GET /api/metrics` - Get analytics metrics

### Health
- `GET /health` - Backend health check

## Error Handling

The frontend handles API errors gracefully:
- Network errors show user-friendly messages
- Backend errors display error details
- Failed ticket creation allows retry
- Chat errors fall back to error message display

## Testing

1. Start the backend server
2. Start the frontend dev server
3. Open the chat panel
4. Send a message - it should call the real backend API
5. Check browser console for API calls
6. Verify responses include KB references and confidence scores

## Troubleshooting

### CORS Errors

If you see CORS errors, ensure:
- Backend CORS_ORIGINS includes your frontend URL
- Backend is running and accessible
- Frontend VITE_API_BASE_URL matches backend URL

### API Connection Failed

- Check backend is running on port 8000
- Verify VITE_API_BASE_URL is correct
- Check browser console for detailed error messages
- Ensure backend health endpoint responds: `http://localhost:8000/health`

### Session Issues

- Clear localStorage if session ID issues occur
- Session ID is stored in `helpdesk_session_id` key
- Each browser tab gets the same session ID

