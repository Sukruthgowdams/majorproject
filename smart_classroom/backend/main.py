"""
FastAPI main application for Smart Classroom Management System.
"""

import sys
import io

# Force UTF-8 encoding for stdout/stderr to prevent charmap errors on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from backend.api.routes import router
from backend.auth.auth_routes import auth_router
from backend.controllers.dashboard_controller import dashboard_router
from backend.controllers.user_controller import user_router
from backend.controllers.assignment_controller import assignment_router
from backend.controllers.submission_controller import submission_router
from backend.controllers.notes_controller import notes_router
from backend.controllers.chat_controller import chat_router
from backend.config.settings import settings

# Create FastAPI app
app = FastAPI(
    title="Smart Classroom Management System",
    description="AI-powered classroom management with multi-agent architecture, RAG, and RBAC",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS for Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
        f"http://{settings.frontend_host}:{settings.frontend_port}",
        "*"  # In production, specify exact origins
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api/v1", tags=["Smart Classroom"])
app.include_router(auth_router, prefix="/api/v1", tags=["Authentication"])
app.include_router(dashboard_router, prefix="/api/v1", tags=["Dashboards"])
app.include_router(user_router, prefix="/api/v1", tags=["Admin – User Management"])
app.include_router(assignment_router, prefix="/api/v1", tags=["Assignments"])
app.include_router(submission_router, prefix="/api/v1", tags=["Submissions"])
app.include_router(notes_router,      prefix="/api/v1", tags=["Notes"])
app.include_router(chat_router,       prefix="/api/v1", tags=["AI Chat"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Smart Classroom Management System API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health"
    }


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    print("=" * 60)
    print("Smart Classroom Management System Starting...")
    print("=" * 60)
    print(f"Environment: {settings.environment}")
    print(f"Backend: http://{settings.backend_host}:{settings.backend_port}")
    print(f"API Docs: http://{settings.backend_host}:{settings.backend_port}/docs")
    print(f"LLM Model: {settings.llm_model}")
    print("=" * 60)
    
    # Seed the default admin account
    try:
        from backend.utils.sqlite_client import get_supabase_client
        db = get_supabase_client()
        db.seed_default_admin()
    except Exception as e:
        print(f"[WARN] Failed to seed admin account: {e}")

    # Pre-load RAG system so first request doesn't timeout
    print("[INFO] Pre-loading RAG system (embedding model + FAISS index)...")
    try:
        from backend.agents.doubt_agent import get_doubt_agent
        get_doubt_agent()
        print("[SUCCESS] RAG system pre-loaded and ready!")
    except Exception as e:
        print(f"[WARN] Failed to pre-load RAG system: {e}")
        print("[INFO] RAG will load on first request instead.")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    print("\nShutting down Smart Classroom Management System...")


def main():
    """Run the FastAPI application."""
    uvicorn.run(
        "backend.main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    main()
