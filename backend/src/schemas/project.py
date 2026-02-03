"""Project schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    """Request to create a new project."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    template_id: Optional[str] = None


class ProjectUpdate(BaseModel):
    """Request to update a project."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    template_id: Optional[str] = None


class ProjectResponse(BaseModel):
    """Project response."""
    id: str
    name: str
    description: Optional[str]
    status: str
    template_id: Optional[str]
    document_count: int = 0
    extraction_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectListResponse(BaseModel):
    """List of projects response."""
    projects: List[ProjectResponse]
    total: int


class ProjectStatusResponse(BaseModel):
    """Project processing status."""
    project_id: str
    status: str
    documents_total: int
    documents_parsed: int
    extractions_total: int
    extractions_completed: int
    extractions_pending_review: int
    message: Optional[str] = None
