"""Project model."""
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base
from .enums import ProjectStatus

if TYPE_CHECKING:
    from .document import Document
    from .field_template import FieldTemplate


class Project(Base):
    """A review project containing documents and extraction configuration."""

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), default=ProjectStatus.CREATED.value
    )
    template_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("field_templates.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    documents: Mapped[List["Document"]] = relationship(
        "Document", back_populates="project", cascade="all, delete-orphan"
    )
    template: Mapped[Optional["FieldTemplate"]] = relationship(
        "FieldTemplate", back_populates="projects"
    )
