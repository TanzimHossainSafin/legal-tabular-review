"""Document schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class DocumentResponse(BaseModel):
    """Document response."""
    id: str
    project_id: str
    filename: str
    file_type: str
    file_size: int
    page_count: int
    parsing_status: str
    parsing_error: Optional[str] = None
    structure: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """List of documents response."""
    documents: List[DocumentResponse]
    total: int
