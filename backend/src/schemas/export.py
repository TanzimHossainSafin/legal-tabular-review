"""Export schemas."""
from typing import Optional, List
from pydantic import BaseModel
from enum import Enum


class ExportFormat(str, Enum):
    """Supported export formats."""
    CSV = "csv"
    EXCEL = "excel"


class ExportRequest(BaseModel):
    """Request to export project data."""
    project_id: str
    format: ExportFormat = ExportFormat.CSV
    include_citations: bool = True
    include_confidence: bool = True
    include_raw_text: bool = False
    include_review_status: bool = True
    selected_fields: Optional[List[str]] = None
    filter_status: Optional[List[str]] = None


class ExportResponse(BaseModel):
    """Export response with file info."""
    filename: str
    content_type: str
    file_size: int
