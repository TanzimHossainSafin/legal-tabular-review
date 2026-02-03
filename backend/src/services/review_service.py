"""Review service for managing extraction reviews."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import FieldExtraction, Review, ReviewStatus


class ReviewService:
    """Manage review workflow for extracted fields."""

    @staticmethod
    async def submit_review(
        db: AsyncSession,
        extraction_id: str,
        new_status: ReviewStatus,
        manual_value: Optional[str] = None,
        notes: Optional[str] = None,
        reviewer_id: Optional[str] = None
    ) -> Review:
        """Submit a review action on an extraction."""
        # Get the extraction
        result = await db.execute(
            select(FieldExtraction).where(FieldExtraction.id == extraction_id)
        )
        extraction = result.scalar_one_or_none()
        if not extraction:
            raise ValueError(f"Extraction not found: {extraction_id}")

        # Create review record
        review = Review(
            id=str(uuid4()),
            extraction_id=extraction_id,
            reviewer_id=reviewer_id,
            previous_status=extraction.review_status,
            new_status=new_status.value,
            previous_value=extraction.final_value,
            new_value=manual_value if new_status == ReviewStatus.MANUAL_UPDATED else None,
            notes=notes,
            timestamp=datetime.utcnow()
        )

        # Update extraction
        extraction.review_status = new_status.value
        if new_status == ReviewStatus.MANUAL_UPDATED and manual_value is not None:
            extraction.manual_value = manual_value

        db.add(review)
        await db.commit()
        await db.refresh(review)

        return review

    @staticmethod
    async def get_review_history(
        db: AsyncSession,
        extraction_id: str
    ) -> List[Review]:
        """Get review history for an extraction."""
        result = await db.execute(
            select(Review)
            .where(Review.extraction_id == extraction_id)
            .order_by(Review.timestamp.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def batch_review(
        db: AsyncSession,
        extraction_ids: List[str],
        new_status: ReviewStatus,
        notes: Optional[str] = None,
        reviewer_id: Optional[str] = None
    ) -> List[Review]:
        """Apply the same review action to multiple extractions."""
        reviews = []
        for extraction_id in extraction_ids:
            try:
                review = await ReviewService.submit_review(
                    db=db,
                    extraction_id=extraction_id,
                    new_status=new_status,
                    notes=notes,
                    reviewer_id=reviewer_id
                )
                reviews.append(review)
            except ValueError:
                continue  # Skip missing extractions
        return reviews

    @staticmethod
    def calculate_review_stats(extractions: List[FieldExtraction]) -> Dict[str, Any]:
        """Calculate review statistics for a set of extractions."""
        total = len(extractions)
        if total == 0:
            return {
                "total": 0,
                "pending": 0,
                "confirmed": 0,
                "rejected": 0,
                "manual_updated": 0,
                "missing_data": 0,
                "completion_rate": 0.0,
                "agreement_rate": 0.0
            }

        status_counts = {
            ReviewStatus.PENDING.value: 0,
            ReviewStatus.CONFIRMED.value: 0,
            ReviewStatus.REJECTED.value: 0,
            ReviewStatus.MANUAL_UPDATED.value: 0,
            ReviewStatus.MISSING_DATA.value: 0
        }

        for ext in extractions:
            status = ext.review_status
            if status in status_counts:
                status_counts[status] += 1

        reviewed = total - status_counts[ReviewStatus.PENDING.value]
        confirmed = status_counts[ReviewStatus.CONFIRMED.value]

        return {
            "total": total,
            "pending": status_counts[ReviewStatus.PENDING.value],
            "confirmed": confirmed,
            "rejected": status_counts[ReviewStatus.REJECTED.value],
            "manual_updated": status_counts[ReviewStatus.MANUAL_UPDATED.value],
            "missing_data": status_counts[ReviewStatus.MISSING_DATA.value],
            "completion_rate": (reviewed / total) * 100 if total > 0 else 0.0,
            "agreement_rate": (confirmed / reviewed) * 100 if reviewed > 0 else 0.0
        }
