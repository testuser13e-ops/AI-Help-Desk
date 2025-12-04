"""
Main FastAPI application entry point
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from sqlalchemy import text
from app.core.config import settings
from app.core.database import engine
from app.api import chat, tickets, metrics, kb_validation, kb_accuracy_validation, kb_completeness_validation
import logging

# Configure logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL, logging.INFO))
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    # Startup
    try:
        logger.info("Starting AI Help Desk API...")
        logger.info(f"Environment: {settings.ENVIRONMENT}")
        logger.info(f"LLM Provider: {settings.LLM_PROVIDER}")
        logger.info(f"Embedding Provider: {settings.EMBEDDING_PROVIDER}")
        
        # Test database connection
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database connection successful")
        except Exception as e:
            logger.warning(f"Database connection test failed: {e}")
            logger.warning("Application will start but database operations may fail")
        
        logger.info("Startup complete")
    except Exception as e:
        logger.error(f"Startup error: {e}")
        # Don't raise - allow app to start even if some checks fail
    
    yield
    
    # Shutdown (if needed)
    logger.info("Shutting down AI Help Desk API...")


app = FastAPI(
    title="AI Help Desk API",
    description="RAG-based AI Help Desk Platform for CyberLab",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Configuration
try:
    cors_origins = settings.CORS_ORIGINS
    logger.info(f"CORS origins configured: {cors_origins}")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
except Exception as e:
    logger.error(f"Error configuring CORS: {e}")
    # Fallback CORS configuration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Include routers
try:
    app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
    app.include_router(tickets.router, prefix="/api/tickets", tags=["tickets"])
    app.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])
    app.include_router(kb_validation.router, prefix="/api/kb", tags=["kb"])
    app.include_router(kb_accuracy_validation.router, prefix="/api/accuracy", tags=["kb accuracy validation"])
    app.include_router(kb_completeness_validation.router, prefix="/api/completeness", tags=["kb completeness validation"])
    logger.info("API routers registered successfully")
except Exception as e:
    logger.error(f"Error registering routers: {e}")
    raise


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "AI Help Desk API",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    health_status = {
        "status": "healthy",
        "service": "AI Help Desk API",
        "version": "1.0.0"
    }
    
    # Check database connection
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        health_status["database"] = "connected"
    except Exception as e:
        health_status["database"] = f"error: {str(e)}"
        health_status["status"] = "degraded"
    
    return health_status


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)}
    )

