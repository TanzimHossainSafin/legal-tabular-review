"""Review schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel

from ..models.enums import ReviewStatus


class ReviewRequest(BaseModel):
    """Request to submit a review action."""
    extraction_id: str
    review_status: ReviewStatus
    manual_value: Optional[str] = None
    notes: Optional[str] = None
    reviewer_id: Optional[str] = None


class ReviewResponse(BaseModel):
    """Review action response."""
    id: str
    extraction_id: str
    reviewer_id: Optional[str]
    previous_status: str
    new_status: str
    previous_value: Optional[str]
    new_value: Optional[str]
    notes: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


class ReviewHistoryResponse(BaseModel):
    """Review history for an extraction."""
    extraction_id: str
    reviews: List[ReviewResponse]
    total: int
