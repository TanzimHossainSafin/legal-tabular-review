"""Extraction API endpoints."""
from typing import List, Dict, Any
from uuid import uuid4
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import get_db
from ..models import (
    Project, Document, FieldTemplate, FieldExtraction,
    ProjectStatus, ExtractionStatus, ReviewStatus
)
from ..schemas import (
    ExtractionResponse,
    ExtractionTableResponse,
    ExtractionUpdateRequest,
    ExtractionCellData,
    DocumentRowData
)
from ..services import ExtractionService

router = APIRouter(prefix="/extractions", tags=["extractions"])


async def run_extraction_task(project_id: str):
    """Background task to run extraction on all documents."""
    from ..database import async_session_maker

    extraction_service = ExtractionService()

    async with async_session_maker() as db:
        # Get project with template
        result = await db.execute(
            select(Project)
            .options(selectinload(Project.template))
            .where(Project.id == project_id)
        )
        project = result.scalar_one_or_none()
        if not project or not project.template:
            return

        field_definitions = project.template.fields

        # Update project status
        project.status = ProjectStatus.PROCESSING.value
        await db.commit()

        # Get all parsed documents
        doc_result = await db.execute(
            select(Document)
            .where(Document.project_id == project_id)
            .where(Document.parsing_status == "COMPLETED")
        )
        documents = list(doc_result.scalars().all())

        for document in documents:
            if not document.parsed_text:
                continue

            # Extract all fields for this document
            for field_def in field_definitions:
                # Check if extraction already exists
                existing = await db.execute(
                    select(FieldExtraction)
                    .where(FieldExtraction.document_id == document.id)
                    .where(FieldExtraction.field_id == field_def["field_id"])
                )
                if existing.scalar_one_or_none():
                    continue

                # Create extraction record
                extraction = FieldExtraction(
                    id=str(uuid4()),
                    document_id=document.id,
                    field_id=field_def["field_id"],
                    field_name=field_def["field_name"],
                    extraction_status=ExtractionStatus.IN_PROGRESS.value,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                db.add(extraction)
                await db.commit()

                try:
                    # Run extraction
                    result = await extraction_service.extract_field(
                        document_text=document.parsed_text,
                        field_definition=field_def,
                        document_name=document.filename
                    )

                    # Update extraction with results
                    extraction.ai_value = result.get("ai_value")
                    extraction.normalized_value = result.get("normalized_value")
                    extraction.raw_text = result.get("raw_text")
                    extraction.confidence_score = result.get("confidence_score", 0.0)
                    extraction.citations = result.get("citations")
                    extraction.normalization_details = result.get("normalization_details")
                    extraction.extraction_status = result.get("extraction_status", "COMPLETED")
                    extraction.extraction_error = result.get("extraction_error")
                    extraction.review_status = ReviewStatus.PENDING.value

                except Exception as e:
                    extraction.extraction_status = ExtractionStatus.FAILED.value
                    extraction.extraction_error = str(e)

                extraction.updated_at = datetime.utcnow()
                await db.commit()

        # Update project status
        project.status = ProjectStatus.EXTRACTION_COMPLETE.value
        project.updated_at = datetime.utcnow()
        await db.commit()


@router.post("/{project_id}/extract")
async def trigger_extraction(
    project_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Trigger field extraction for all documents in a project."""
    # Verify project exists and has a template
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.template))
        .where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not project.template:
        raise HTTPException(status_code=400, detail="Project has no template assigned")

    # Check for parsed documents
    doc_result = await db.execute(
        select(Document)
        .where(Document.project_id == project_id)
        .where(Document.parsing_status == "COMPLETED")
    )
    documents = list(doc_result.scalars().all())
    if not documents:
        raise HTTPException(status_code=400, detail="No parsed documents available")

    # Queue extraction task
    background_tasks.add_task(run_extraction_task, project_id)

    return {
        "status": "queued",
        "project_id": project_id,
        "documents": len(documents),
        "fields": len(project.template.fields)
    }


@router.get("/{project_id}", response_model=List[ExtractionResponse])
async def list_extractions(
    project_id: str,
    document_id: str = None,
    field_id: str = None,
    db: AsyncSession = Depends(get_db)
) -> List[ExtractionResponse]:
    """List extractions for a project."""
    query = (
        select(FieldExtraction)
        .join(Document)
        .where(Document.project_id == project_id)
    )

    if document_id:
        query = query.where(FieldExtraction.document_id == document_id)
    if field_id:
        query = query.where(FieldExtraction.field_id == field_id)

    result = await db.execute(query.order_by(FieldExtraction.created_at))
    extractions = list(result.scalars().all())

    return [
        ExtractionResponse(
            id=e.id,
            document_id=e.document_id,
            field_id=e.field_id,
            field_name=e.field_name,
            ai_value=e.ai_value,
            normalized_value=e.normalized_value,
            raw_text=e.raw_text,
            confidence_score=e.confidence_score,
            citations=e.citations,
            normalization_details=e.normalization_details,
            review_status=e.review_status,
            manual_value=e.manual_value,
            final_value=e.final_value,
            extraction_status=e.extraction_status,
            extraction_error=e.extraction_error,
            created_at=e.created_at,
            updated_at=e.updated_at
        )
        for e in extractions
    ]


@router.get("/{project_id}/table", response_model=ExtractionTableResponse)
async def get_extraction_table(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> ExtractionTableResponse:
    """Get extraction data in tabular format for comparison."""
    # Get project with template
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.template))
        .where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    field_definitions = project.template.fields if project.template else []

    # Get all documents
    doc_result = await db.execute(
        select(Document)
        .where(Document.project_id == project_id)
        .order_by(Document.filename)
    )
    documents = list(doc_result.scalars().all())

    # Get all extractions
    ext_result = await db.execute(
        select(FieldExtraction)
        .join(Document)
        .where(Document.project_id == project_id)
    )
    extractions = list(ext_result.scalars().all())

    # Build extraction lookup: document_id -> field_id -> extraction
    ext_lookup: Dict[str, Dict[str, FieldExtraction]] = {}
    for ext in extractions:
        if ext.document_id not in ext_lookup:
            ext_lookup[ext.document_id] = {}
        ext_lookup[ext.document_id][ext.field_id] = ext

    # Build document rows
    document_rows = []
    for doc in documents:
        fields_data = {}
        doc_extractions = ext_lookup.get(doc.id, {})

        for field_def in field_definitions:
            field_id = field_def["field_id"]
            ext = doc_extractions.get(field_id)

            if ext:
                citation_summary = ""
                if ext.citations:
                    loc = ext.citations.get("location", "")
                    citation_summary = f"{doc.filename}: {loc}" if loc else doc.filename

                fields_data[field_id] = ExtractionCellData(
                    extraction_id=ext.id,
                    value=ext.final_value,
                    confidence=ext.confidence_score,
                    review_status=ext.review_status,
                    raw_text=ext.raw_text,
                    citation_summary=citation_summary
                )
            else:
                fields_data[field_id] = ExtractionCellData(
                    extraction_id="",
                    value=None,
                    confidence=0.0,
                    review_status="NOT_EXTRACTED",
                    raw_text=None,
                    citation_summary=None
                )

        document_rows.append(DocumentRowData(
            document_id=doc.id,
            document_name=doc.filename,
            fields=fields_data
        ))

    return ExtractionTableResponse(
        project_id=project_id,
        field_definitions=field_definitions,
        documents=document_rows,
        total_documents=len(documents),
        total_fields=len(field_definitions)
    )


@router.get("/{project_id}/{extraction_id}", response_model=ExtractionResponse)
async def get_extraction(
    project_id: str,
    extraction_id: str,
    db: AsyncSession = Depends(get_db)
) -> ExtractionResponse:
    """Get a single extraction."""
    result = await db.execute(
        select(FieldExtraction)
        .join(Document)
        .where(FieldExtraction.id == extraction_id)
        .where(Document.project_id == project_id)
    )
    extraction = result.scalar_one_or_none()
    if not extraction:
        raise HTTPException(status_code=404, detail="Extraction not found")

    return ExtractionResponse(
        id=extraction.id,
        document_id=extraction.document_id,
        field_id=extraction.field_id,
        field_name=extraction.field_name,
        ai_value=extraction.ai_value,
        normalized_value=extraction.normalized_value,
        raw_text=extraction.raw_text,
        confidence_score=extraction.confidence_score,
        citations=extraction.citations,
        normalization_details=extraction.normalization_details,
        review_status=extraction.review_status,
        manual_value=extraction.manual_value,
        final_value=extraction.final_value,
        extraction_status=extraction.extraction_status,
        extraction_error=extraction.extraction_error,
        created_at=extraction.created_at,
        updated_at=extraction.updated_at
    )


@router.post("/{project_id}/re-extract")
async def re_extract_all(
    project_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Re-run extraction for all documents (e.g., after template update)."""
    # Delete existing extractions
    result = await db.execute(
        select(FieldExtraction)
        .join(Document)
        .where(Document.project_id == project_id)
    )
    extractions = list(result.scalars().all())

    for ext in extractions:
        await db.delete(ext)
    await db.commit()

    # Trigger new extraction
    background_tasks.add_task(run_extraction_task, project_id)

    return {
        "status": "queued",
        "project_id": project_id,
        "deleted_extractions": len(extractions)
    }
