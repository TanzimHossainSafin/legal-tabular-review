"""Extraction schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from ..models.enums import ReviewStatus


class CitationInfo(BaseModel):
    """Citation information for an extracted value."""
    document: str
    page: Optional[int] = None
    section: Optional[str] = None
    line: Optional[int] = None
    bounding_box: Optional[Dict[str, float]] = None


class NormalizationInfo(BaseModel):
    """Normalization details for an extracted value."""
    input_format: Optional[str] = None
    output_format: Optional[str] = None
    transformation: Optional[str] = None
    validation_errors: Optional[List[str]] = None


class ExtractionResponse(BaseModel):
    """Single field extraction response."""
    id: str
    document_id: str
    field_id: str
    field_name: str
    ai_value: Optional[str] = None
    normalized_value: Optional[str] = None
    raw_text: Optional[str] = None
    confidence_score: float
    citations: Optional[Dict[str, Any]] = None
    normalization_details: Optional[Dict[str, Any]] = None
    review_status: str
    manual_value: Optional[str] = None
    final_value: Optional[str] = None
    extraction_status: str
    extraction_error: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ExtractionCellData(BaseModel):
    """Data for a single cell in the extraction table."""
    extraction_id: str
    value: Optional[str] = None
    confidence: float = 0.0
    review_status: str
    raw_text: Optional[str] = None
    citation_summary: Optional[str] = None


class DocumentRowData(BaseModel):
    """Row data for a document in the extraction table."""
    document_id: str
    document_name: str
    fields: Dict[str, ExtractionCellData]


class ExtractionTableResponse(BaseModel):
    """Tabular view of extractions for comparison."""
    project_id: str
    field_definitions: List[Dict[str, Any]]
    documents: List[DocumentRowData]
    total_documents: int
    total_fields: int


class ExtractionUpdateRequest(BaseModel):
    """Request to update an extraction (for review)."""
    review_status: ReviewStatus
    manual_value: Optional[str] = None
    notes: Optional[str] = None
