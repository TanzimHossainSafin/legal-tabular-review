"""Review API endpoints."""
from typing import List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import FieldExtraction, Review, Document, ReviewStatus
from ..schemas import ReviewRequest, ReviewResponse
from ..services import ReviewService

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.post("", response_model=ReviewResponse)
async def submit_review(
    data: ReviewRequest,
    db: AsyncSession = Depends(get_db)
) -> ReviewResponse:
    """Submit a review action on an extraction."""
    try:
        review = await ReviewService.submit_review(
            db=db,
            extraction_id=data.extraction_id,
            new_status=data.review_status,
            manual_value=data.manual_value,
            notes=data.notes,
            reviewer_id=data.reviewer_id
        )
        return ReviewResponse(
            id=review.id,
            extraction_id=review.extraction_id,
            reviewer_id=review.reviewer_id,
            previous_status=review.previous_status,
            new_status=review.new_status,
            previous_value=review.previous_value,
            new_value=review.new_value,
            notes=review.notes,
            timestamp=review.timestamp
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/batch")
async def batch_review(
    extraction_ids: List[str],
    review_status: ReviewStatus,
    notes: str = None,
    reviewer_id: str = None,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Apply the same review action to multiple extractions."""
    reviews = await ReviewService.batch_review(
        db=db,
        extraction_ids=extraction_ids,
        new_status=review_status,
        notes=notes,
        reviewer_id=reviewer_id
    )
    return {
        "status": "completed",
        "reviewed_count": len(reviews),
        "requested_count": len(extraction_ids)
    }


@router.get("/{extraction_id}/history", response_model=List[ReviewResponse])
async def get_review_history(
    extraction_id: str,
    db: AsyncSession = Depends(get_db)
) -> List[ReviewResponse]:
    """Get review history for an extraction."""
    # Verify extraction exists
    result = await db.execute(
        select(FieldExtraction).where(FieldExtraction.id == extraction_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Extraction not found")

    reviews = await ReviewService.get_review_history(db, extraction_id)

    return [
        ReviewResponse(
            id=r.id,
            extraction_id=r.extraction_id,
            reviewer_id=r.reviewer_id,
            previous_status=r.previous_status,
            new_status=r.new_status,
            previous_value=r.previous_value,
            new_value=r.new_value,
            notes=r.notes,
            timestamp=r.timestamp
        )
        for r in reviews
    ]


@router.get("/project/{project_id}/stats")
async def get_project_review_stats(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Get review statistics for a project."""
    result = await db.execute(
        select(FieldExtraction)
        .join(Document)
        .where(Document.project_id == project_id)
    )
    extractions = list(result.scalars().all())

    return ReviewService.calculate_review_stats(extractions)
