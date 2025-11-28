# AI Help Desk Platform

A next-generation AI-powered help desk platform with RAG (Retrieval-Augmented Generation) capabilities, built with FastAPI backend and React frontend.

## 🏗️ Architecture

- **Backend**: FastAPI (Python) with PostgreSQL + pgvector
- **Frontend**: React with Material-UI
- **Database**: PostgreSQL with pgvector extension
- **AI**: RAG-based responses using local knowledge base
- **Deployment**: Neon (database) + Render (backend & frontend)

## 📚 Documentation

All documentation is located in `Backend/Documnets/`:

- **[ARCHITECTURE.md](Backend/Documnets/ARCHITECTURE.md)** - System architecture and component details
- **[API.md](Backend/Documnets/API.md)** - Complete API documentation
- **[DEPLOYMENT.md](Backend/Documnets/DEPLOYMENT.md)** - Production deployment guide (Neon + Render)
- **[TESTING.md](Backend/Documnets/TESTING.md)** - Testing documentation and test suite
- **[KB_STRUCTURE.md](Backend/Documnets/KB_STRUCTURE.md)** - Knowledge base structure and management

## 🚀 Quick Start (Local Development)

### Prerequisites

- Python 3.9+
- Node.js 18+
- PostgreSQL 14+ with pgvector (or Docker)
- Git

### Step 1: Setup Database

#### Option A: Docker (Recommended)

```bash
# Start PostgreSQL with pgvector
docker run -d \
  --name helpdesk-postgres \
  -e POSTGRES_USER=helpdesk \
  -e POSTGRES_PASSWORD=helpdesk_password \
  -e POSTGRES_DB=helpdesk_db \
  -p 5432:5432 \
  pgvector/pgvector:pg14

# Wait for database to be ready
sleep 10
```

#### Option B: Local PostgreSQL

```sql
CREATE DATABASE helpdesk_db;
CREATE EXTENSION vector;
```

### Step 2: Setup Backend

```bash
# Navigate to backend
cd Backend

# Create virtual environment
python3 -m venv env
source env/bin/activate  # On Windows: env\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp env.example .env

# Edit .env file with your database URL
nano .env  # or use your preferred editor
```

**Update `.env` file:**
```env
DATABASE_URL=postgresql://helpdesk:helpdesk_password@localhost:5432/helpdesk_db
LLM_PROVIDER=template
EMBEDDING_PROVIDER=local
LOCAL_EMBEDDING_MODEL=all-MiniLM-L6-v2
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
ENVIRONMENT=development
```

### Step 3: Initialize Database

```bash
# Initialize database schema
python scripts/init_db.py

# Ingest knowledge base
python scripts/ingest_kb.py
```

### Step 4: Start Backend

```bash
# Run backend server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at: `http://localhost:8000`
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### Step 5: Setup Frontend

```bash
# Navigate to frontend (in a new terminal)
cd dsai-help-desk-main

# Install dependencies
npm install

# Create .env file
echo "VITE_API_BASE_URL=http://localhost:8000" > .env

# Start development server
npm run dev
```

Frontend will be available at: `http://localhost:5173`

## 🧪 Running Tests

```bash
cd Backend
source env/bin/activate
pytest tests/ -v
```

**Test Coverage:**
- 40 Unit Tests
- 5 End-to-End Tests
- 100% Pass Rate

See [TESTING.md](Backend/Documnets/TESTING.md) for details.

## 📦 Project Structure

```
demo/
├── Backend/                 # FastAPI backend
│   ├── app/                 # Application code
│   │   ├── api/             # API endpoints
│   │   ├── core/            # Core configuration
│   │   ├── models/          # Database models
│   │   └── services/        # Business logic services
│   ├── alembic/             # Database migrations
│   ├── scripts/             # Utility scripts
│   ├── tests/               # Test suite
│   ├── Documnets/           # Documentation
│   ├── Dockerfile           # Docker configuration
│   ├── render.yaml          # Render deployment config
│   └── requirements.txt     # Python dependencies
│
├── dsai-help-desk-main/     # React frontend
│   ├── src/                 # Source code
│   │   ├── components/      # React components
│   │   ├── utils/           # Utilities (API service)
│   │   └── App.jsx          # Main app component
│   ├── public/              # Static assets
│   └── package.json         # Node dependencies
│
└── kb/                      # Knowledge base (Markdown files)
    ├── 00-platform-overview.md
    ├── 01-access-and-authentication-v2.1.md
    └── ... (11 KB documents)
```



**Ready to start?** Follow the [Quick Start](#-quick-start-local-development) section above!
