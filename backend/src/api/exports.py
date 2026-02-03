"""Export API endpoints."""
from typing import List, Dict, Any
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import get_db
from ..models import Project, Document, FieldExtraction
from ..schemas import ExportRequest, ExportFormat
from ..services import ExportService

router = APIRouter(prefix="/export", tags=["export"])


async def get_export_data(
    project_id: str,
    db: AsyncSession,
    selected_fields: List[str] = None,
    filter_status: List[str] = None
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Get data for export."""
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

    # Filter field definitions if specified
    if selected_fields:
        field_definitions = [
            f for f in field_definitions
            if f["field_id"] in selected_fields
        ]

    # Get all documents
    doc_result = await db.execute(
        select(Document)
        .where(Document.project_id == project_id)
        .order_by(Document.filename)
    )
    documents = list(doc_result.scalars().all())

    # Get all extractions
    query = (
        select(FieldExtraction)
        .join(Document)
        .where(Document.project_id == project_id)
    )
    if filter_status:
        query = query.where(FieldExtraction.review_status.in_(filter_status))

    ext_result = await db.execute(query)
    extractions = list(ext_result.scalars().all())

    # Build extraction lookup
    ext_lookup: Dict[str, Dict[str, FieldExtraction]] = {}
    for ext in extractions:
        if ext.document_id not in ext_lookup:
            ext_lookup[ext.document_id] = {}
        ext_lookup[ext.document_id][ext.field_id] = ext

    # Build export data
    export_documents = []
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

                fields_data[field_id] = {
                    "extraction_id": ext.id,
                    "value": ext.final_value,
                    "confidence": ext.confidence_score,
                    "review_status": ext.review_status,
                    "raw_text": ext.raw_text,
                    "citation_summary": citation_summary
                }
            else:
                fields_data[field_id] = {
                    "extraction_id": "",
                    "value": None,
                    "confidence": 0.0,
                    "review_status": "NOT_EXTRACTED",
                    "raw_text": None,
                    "citation_summary": None
                }

        export_documents.append({
            "document_id": doc.id,
            "document_name": doc.filename,
            "fields": fields_data
        })

    return export_documents, field_definitions


@router.get("/{project_id}/csv")
async def export_csv(
    project_id: str,
    include_citations: bool = True,
    include_confidence: bool = True,
    include_raw_text: bool = False,
    include_review_status: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """Export project data to CSV."""
    documents, field_definitions = await get_export_data(project_id, db)

    csv_content = ExportService.export_to_csv(
        documents=documents,
        field_definitions=field_definitions,
        include_citations=include_citations,
        include_confidence=include_confidence,
        include_raw_text=include_raw_text,
        include_review_status=include_review_status
    )

    return StreamingResponse(
        BytesIO(csv_content.encode("utf-8")),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=export_{project_id}.csv"
        }
    )


@router.get("/{project_id}/excel")
async def export_excel(
    project_id: str,
    include_citations: bool = True,
    include_confidence: bool = True,
    include_raw_text: bool = False,
    include_review_status: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """Export project data to Excel."""
    # Get project name
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    documents, field_definitions = await get_export_data(project_id, db)

    try:
        excel_content = ExportService.export_to_excel(
            documents=documents,
            field_definitions=field_definitions,
            project_name=project.name,
            include_citations=include_citations,
            include_confidence=include_confidence,
            include_raw_text=include_raw_text,
            include_review_status=include_review_status
        )
    except ImportError:
        raise HTTPException(
            status_code=501,
            detail="Excel export requires openpyxl library"
        )

    return StreamingResponse(
        BytesIO(excel_content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=export_{project_id}.xlsx"
        }
    )


@router.post("")
async def export_custom(
    data: ExportRequest,
    db: AsyncSession = Depends(get_db)
):
    """Export with custom configuration."""
    documents, field_definitions = await get_export_data(
        project_id=data.project_id,
        db=db,
        selected_fields=data.selected_fields,
        filter_status=data.filter_status
    )

    if data.format == ExportFormat.CSV:
        csv_content = ExportService.export_to_csv(
            documents=documents,
            field_definitions=field_definitions,
            include_citations=data.include_citations,
            include_confidence=data.include_confidence,
            include_raw_text=data.include_raw_text,
            include_review_status=data.include_review_status
        )
        return StreamingResponse(
            BytesIO(csv_content.encode("utf-8")),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=export_{data.project_id}.csv"
            }
        )
    else:
        # Get project name
        result = await db.execute(
            select(Project).where(Project.id == data.project_id)
        )
        project = result.scalar_one_or_none()

        try:
            excel_content = ExportService.export_to_excel(
                documents=documents,
                field_definitions=field_definitions,
                project_name=project.name if project else "Export",
                include_citations=data.include_citations,
                include_confidence=data.include_confidence,
                include_raw_text=data.include_raw_text,
                include_review_status=data.include_review_status
            )
        except ImportError:
            raise HTTPException(
                status_code=501,
                detail="Excel export requires openpyxl library"
            )

        return StreamingResponse(
            BytesIO(excel_content),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename=export_{data.project_id}.xlsx"
            }
        )
