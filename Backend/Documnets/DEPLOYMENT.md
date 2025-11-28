# Deployment Guide

## Overview

This guide covers production deployment of the AI Help Desk Platform:
- **Database**: Neon (PostgreSQL with pgvector) - Free tier
- **Backend**: Render (Docker) - Free tier
- **Frontend**: Render (Static Site) - Free tier

## Prerequisites

- GitHub account
- Neon account (for database)
- Render account (for backend and frontend)
- Code pushed to GitHub repositories

## Architecture

```
┌─────────────────┐
│   Frontend      │  Render Static Site
│   (React)       │  https://helpdesk-frontend.onrender.com
└────────┬────────┘
         │ HTTPS
         ↓
┌─────────────────┐
│   Backend       │  Render Web Service (Docker)
│   (FastAPI)     │  https://helpdesk-backend.onrender.com
└────────┬────────┘
         │ PostgreSQL
         ↓
┌─────────────────┐
│   Database      │  Neon PostgreSQL
│   (pgvector)    │  postgresql://...@ep-xxx.neon.tech/...
└─────────────────┘
```

## Step 1: Setup Database on Neon

### 1.1 Create Neon Account

1. Go to https://neon.tech
2. Sign up (free)
3. Create new project

### 1.2 Get Database URL

1. In Neon dashboard, go to your project
2. Click **"Connection Details"**
3. Copy the connection string
4. Format: `postgresql://user:password@ep-xxx.region.aws.neon.tech/dbname?sslmode=require`

**Save this URL** - you'll need it for backend deployment.

### 1.3 Enable pgvector (if needed)

Neon usually has pgvector enabled by default. To verify:

1. Go to Neon SQL Editor
2. Run: `CREATE EXTENSION IF NOT EXISTS vector;`

---

## Step 2: Deploy Backend on Render

### 2.1 Prepare Backend Code

```bash
cd Backend

# Ensure you have these files:
# - Dockerfile ✅
# - render.yaml ✅
# - All application code

# Push to GitHub
git add render.yaml
git commit -m "Add Render configuration"
git push
```

### 2.2 Deploy on Render

1. **Sign up**: https://render.com
2. **New** → **Web Service**
3. **Connect GitHub** → Select your backend repository
4. **Configure Service**:
   - **Name**: `helpdesk-backend`
   - **Environment**: `Docker`
   - **Region**: Choose closest to you
   - **Branch**: `main` (or your default branch)
   - **Root Directory**: `Backend` (if repo is at root) or leave empty
   - **Dockerfile Path**: `Backend/Dockerfile` (or `Dockerfile` if in root)

5. **Add Environment Variables**:
   ```
   DATABASE_URL=postgresql://user:password@ep-xxx.neon.tech/dbname?sslmode=require
   LLM_PROVIDER=template
   EMBEDDING_PROVIDER=local
   LOCAL_EMBEDDING_MODEL=all-MiniLM-L6-v2
   ENVIRONMENT=production
   API_PORT=8000
   CORS_ORIGINS=http://localhost:5173,http://localhost:3000
   ```
   
   **Important**: 
   - Replace `DATABASE_URL` with your Neon database URL
   - `CORS_ORIGINS` will be updated later after frontend deployment

6. **Click "Create Web Service"**
7. **Wait for deployment** (5-10 minutes)

### 2.3 Get Backend URL

After deployment:
- Render provides URL: `https://helpdesk-backend.onrender.com`
- **Copy this URL** - you'll need it for frontend

### 2.4 Initialize Database

After backend is deployed:

1. Go to your backend service on Render
2. Click **"Shell"** tab
3. Run these commands:
   ```bash
   python scripts/init_db.py
   python scripts/ingest_kb.py
   ```

**Expected output:**
```
Enabling pgvector extension...
Creating database tables...
Database tables created successfully!
Loading KB documents...
Found 11 KB documents
...
KB ingestion complete!
```

### 2.5 Verify Backend

```bash
# Test health endpoint
curl https://helpdesk-backend.onrender.com/health

# Test API docs
open https://helpdesk-backend.onrender.com/docs

# Test chat endpoint
curl -X POST https://helpdesk-backend.onrender.com/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "sessionId": "test",
    "message": "What is the help desk?",
    "userRole": "trainee",
    "context": {}
  }'
```

---

## Step 3: Deploy Frontend on Render

### 3.1 Prepare Frontend Code

```bash
cd ../dsai-help-desk-main

# Create .env file with backend URL
echo "VITE_API_BASE_URL=https://helpdesk-backend.onrender.com" > .env

# Commit and push
git add .env
git commit -m "Add production API URL"
git push
```

**Important**: Replace `https://helpdesk-backend.onrender.com` with your actual backend URL.

### 3.2 Deploy on Render

1. **In Render Dashboard** → **New** → **Static Site**
2. **Connect GitHub** → Select your frontend repository
3. **Configure**:
   - **Name**: `helpdesk-frontend`
   - **Branch**: `main` (or your default branch)
   - **Root Directory**: `dsai-help-desk-main` (if repo is at root) or leave empty
   - **Build Command**: `npm install && npm run build`
   - **Publish Directory**: `dist`
   - **Node Version**: `18` (or latest)

4. **Add Environment Variable**:
   ```
   VITE_API_BASE_URL=https://helpdesk-backend.onrender.com
   ```
   
   **Important**: Replace with your actual backend URL

5. **Click "Create Static Site"**
6. **Wait for deployment** (3-5 minutes)

### 3.3 Get Frontend URL

After deployment:
- Render provides URL: `https://helpdesk-frontend.onrender.com`
- **Copy this URL** - you'll need it to update CORS

### 3.4 Verify Frontend

```bash
# Open frontend URL
open https://helpdesk-frontend.onrender.com

# Test that it connects to backend
# Try sending a chat message
```

---


### 4.3 Test End-to-End

1. Open frontend: `https://helpdesk-frontend.onrender.com`
2. Send a test message
3. Verify it reaches backend and gets response

---


**Total: 3 files**

---

## Environment Variables Summary

### Backend (Render)

```env
DATABASE_URL=postgresql://user:pass@ep-xxx.neon.tech/dbname?sslmode=require
LLM_PROVIDER=template
EMBEDDING_PROVIDER=local
LOCAL_EMBEDDING_MODEL=all-MiniLM-L6-v2
ENVIRONMENT=production
API_PORT=8000
CORS_ORIGINS=https://helpdesk-frontend.onrender.com,http://localhost:5173,http://localhost:3000
```

### Frontend (Render)

```env
VITE_API_BASE_URL=https://helpdesk-backend.onrender.com
```

---


---

## Post-Deployment Maintenance

### Update Knowledge Base

When KB files change:

```bash
# Option 1: Via Render Shell
# Go to backend service → Shell
python scripts/ingest_kb.py

# Option 2: Run locally
export DATABASE_URL="your_neon_url"
python scripts/ingest_kb.py
```

### Update Backend Code

1. Push changes to GitHub
2. Render automatically redeploys
3. Wait for deployment to complete
4. Verify health endpoint

### Update Frontend Code

1. Push changes to GitHub
2. Render automatically rebuilds and redeploys
3. Wait for deployment to complete
4. Clear browser cache and test

### Database Backups

**Neon automatically backs up**, but you can also:

```bash
# Manual backup via Neon dashboard
# Or use pg_dump:
pg_dump "your_neon_url" > backup.sql
```

---

## Monitoring

### Backend Health

```bash
# Check health endpoint
curl https://helpdesk-backend.onrender.com/health

# Check API docs
open https://helpdesk-backend.onrender.com/docs
```

### View Logs

**Render Dashboard:**
- Go to service → **Logs** tab
- View real-time logs
- Filter by time/level

### Database Monitoring

**Neon Dashboard:**
- View database metrics
- Check connection count
- Monitor storage usage

---

---

## URLs After Deployment

After completing all steps, you'll have:

- **Frontend**: `https://helpdesk-frontend.onrender.com`
- **Backend**: `https://helpdesk-backend.onrender.com`
- **API Docs**: `https://helpdesk-backend.onrender.com/docs`
- **Database**: Your Neon database URL

---

---

## Support

For issues:
1. Check Render logs
2. Check Neon database status
3. Verify environment variables
4. Test endpoints individually
5. Review this guide's troubleshooting section
