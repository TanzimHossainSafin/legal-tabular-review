"""Field Extraction model."""
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, DateTime, Float, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base
from .enums import ReviewStatus

if TYPE_CHECKING:
    from .document import Document
    from .review import Review


class FieldExtraction(Base):
    """An extracted field value from a document."""

    __tablename__ = "field_extractions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("documents.id"), nullable=False
    )
    field_id: Mapped[str] = mapped_column(String(100), nullable=False)
    field_name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Extraction results
    ai_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    normalized_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Confidence and citations
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    citations: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    # Citation structure: {document, page, section, line, bounding_box}

    # Normalization details
    normalization_details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    # {input_format, output_format, transformation, validation_errors}

    # Review status
    review_status: Mapped[str] = mapped_column(
        String(50), default=ReviewStatus.PENDING.value
    )
    manual_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Processing
    extraction_status: Mapped[str] = mapped_column(String(50), default="PENDING")
    extraction_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    document: Mapped["Document"] = relationship(
        "Document", back_populates="extractions"
    )
    reviews: Mapped[List["Review"]] = relationship(
        "Review", back_populates="extraction", cascade="all, delete-orphan"
    )

    @property
    def final_value(self) -> Optional[str]:
        """Get the final value (manual if updated, otherwise AI)."""
        if self.review_status == ReviewStatus.MANUAL_UPDATED.value:
            return self.manual_value
        return self.normalized_value or self.ai_value
