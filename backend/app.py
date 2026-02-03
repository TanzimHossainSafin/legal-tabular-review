"""Legal Tabular Review API - Main Application."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.database import init_db
from src.api import (
    projects_router,
    documents_router,
    templates_router,
    extractions_router,
    reviews_router,
    exports_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup: Initialize database
    await init_db()
    yield
    # Shutdown: cleanup if needed


app = FastAPI(
    title="Legal Tabular Review API",
    description="""
    A system for extracting key fields from legal documents and presenting them
    in a structured table for side-by-side comparison and review.

    ## Features
    - **Document Ingestion**: Upload PDF, DOCX, HTML, TXT files
    - **Field Templates**: Define custom extraction schemas
    - **AI Extraction**: Extract fields with confidence scores and citations
    - **Review Workflow**: Confirm, reject, or manually update extractions
    - **Export**: Download results as CSV or Excel
    """,
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(projects_router)
app.include_router(documents_router)
app.include_router(templates_router)
app.include_router(extractions_router)
app.include_router(reviews_router)
app.include_router(exports_router)


@app.get("/health")
def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "service": "Legal Tabular Review API"}


@app.get("/")
def root() -> dict:
    """Root endpoint with API information."""
    return {
        "name": "Legal Tabular Review API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }
