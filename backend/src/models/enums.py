"""Enumerations for the Legal Tabular Review system."""
from enum import Enum


class ProjectStatus(str, Enum):
    """Project lifecycle status."""
    CREATED = "CREATED"
    DOCUMENTS_UPLOADED = "DOCUMENTS_UPLOADED"
    PROCESSING = "PROCESSING"
    EXTRACTION_COMPLETE = "EXTRACTION_COMPLETE"
    REVIEWING = "REVIEWING"
    COMPLETED = "COMPLETED"
    ERROR = "ERROR"


class ExtractionStatus(str, Enum):
    """Field extraction status."""
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ReviewStatus(str, Enum):
    """Review status for extracted fields."""
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    MANUAL_UPDATED = "MANUAL_UPDATED"
    MISSING_DATA = "MISSING_DATA"


class FieldType(str, Enum):
    """Supported field types for extraction."""
    STRING = "string"
    DATE = "date"
    CURRENCY = "currency"
    PERCENTAGE = "percentage"
    DURATION = "duration"
    ENUM = "enum"
    LIST = "list"
    NUMBER = "number"
    BOOLEAN = "boolean"
