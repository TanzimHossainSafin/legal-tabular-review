"""Field Template schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from ..models.enums import FieldType


class FieldDefinition(BaseModel):
    """Definition of a single extractable field."""
    field_id: str = Field(..., min_length=1)
    field_name: str = Field(..., min_length=1)
    field_type: FieldType = FieldType.STRING
    required: bool = False
    description: Optional[str] = None
    validation_rules: Optional[Dict[str, Any]] = None
    normalization_policy: Optional[Dict[str, Any]] = None
    extraction_hints: Optional[str] = None
    valid_values: Optional[List[str]] = None  # For enum type


class TemplateCreate(BaseModel):
    """Request to create a field template."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    fields: List[FieldDefinition] = Field(default_factory=list)


class TemplateUpdate(BaseModel):
    """Request to update a field template."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    fields: Optional[List[FieldDefinition]] = None


class TemplateResponse(BaseModel):
    """Template response."""
    id: str
    name: str
    description: Optional[str]
    version: int
    fields: List[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
