"""Document API endpoints."""
import os
import shutil
from typing import List
from uuid import uuid4
from pathlib import Path
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..config import settings
from ..models import Document, Project, ProjectStatus
from ..schemas import DocumentResponse, DocumentListResponse
from ..services import DocumentParser

router = APIRouter(prefix="/documents", tags=["documents"])


async def parse_document_task(document_id: str, file_path: str):
    """Background task to parse a document."""
    from ..database import async_session_maker

    async with async_session_maker() as db:
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()
        if not document:
            return

        try:
            document.parsing_status = "IN_PROGRESS"
            await db.commit()

            # Parse the document
            parsed = DocumentParser.parse(Path(file_path))

            document.parsed_text = parsed.text
            document.page_count = parsed.page_count
            document.structure = parsed.structure
            document.doc_metadata = parsed.metadata
            document.parsing_status = "COMPLETED"
            document.parsing_error = None

        except Exception as e:
            document.parsing_status = "FAILED"
            document.parsing_error = str(e)

        await db.commit()


@router.post("/{project_id}/upload", response_model=DocumentResponse)
async def upload_document(
    project_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
) -> DocumentResponse:
    """Upload a document to a project."""
    # Verify project exists
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Validate file type
    filename = file.filename or "unknown"
    suffix = Path(filename).suffix.lower()
    if suffix not in DocumentParser.SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format: {suffix}. Supported: {DocumentParser.SUPPORTED_FORMATS}"
        )

    # Save file
    doc_id = str(uuid4())
    upload_dir = settings.upload_dir / project_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / f"{doc_id}{suffix}"

    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    file_size = os.path.getsize(file_path)

    # Create document record
    document = Document(
        id=doc_id,
        project_id=project_id,
        filename=filename,
        file_type=suffix[1:],  # Remove leading dot
        file_path=str(file_path),
        file_size=file_size,
        parsing_status="PENDING",
        created_at=datetime.utcnow()
    )
    db.add(document)

    # Update project status
    if project.status == ProjectStatus.CREATED.value:
        project.status = ProjectStatus.DOCUMENTS_UPLOADED.value
        project.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(document)

    # Queue background parsing
    background_tasks.add_task(parse_document_task, doc_id, str(file_path))

    return DocumentResponse(
        id=document.id,
        project_id=document.project_id,
        filename=document.filename,
        file_type=document.file_type,
        file_size=document.file_size,
        page_count=document.page_count,
        parsing_status=document.parsing_status,
        parsing_error=document.parsing_error,
        structure=document.structure,
        metadata=document.doc_metadata,
        created_at=document.created_at
    )


@router.get("/{project_id}", response_model=DocumentListResponse)
async def list_documents(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> DocumentListResponse:
    """List all documents in a project."""
    result = await db.execute(
        select(Document)
        .where(Document.project_id == project_id)
        .order_by(Document.created_at.desc())
    )
    documents = list(result.scalars().all())

    return DocumentListResponse(
        documents=[
            DocumentResponse(
                id=d.id,
                project_id=d.project_id,
                filename=d.filename,
                file_type=d.file_type,
                file_size=d.file_size,
                page_count=d.page_count,
                parsing_status=d.parsing_status,
                parsing_error=d.parsing_error,
                structure=d.structure,
                metadata=d.doc_metadata,
                created_at=d.created_at
            )
            for d in documents
        ],
        total=len(documents)
    )


@router.get("/{project_id}/{document_id}", response_model=DocumentResponse)
async def get_document(
    project_id: str,
    document_id: str,
    db: AsyncSession = Depends(get_db)
) -> DocumentResponse:
    """Get document details."""
    result = await db.execute(
        select(Document)
        .where(Document.id == document_id)
        .where(Document.project_id == project_id)
    )
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return DocumentResponse(
        id=document.id,
        project_id=document.project_id,
        filename=document.filename,
        file_type=document.file_type,
        file_size=document.file_size,
        page_count=document.page_count,
        parsing_status=document.parsing_status,
        parsing_error=document.parsing_error,
        structure=document.structure,
        metadata=document.doc_metadata,
        created_at=document.created_at
    )


@router.delete("/{project_id}/{document_id}")
async def delete_document(
    project_id: str,
    document_id: str,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Delete a document."""
    result = await db.execute(
        select(Document)
        .where(Document.id == document_id)
        .where(Document.project_id == project_id)
    )
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # Delete file
    try:
        os.remove(document.file_path)
    except OSError:
        pass

    await db.delete(document)
    await db.commit()

    return {"status": "deleted", "document_id": document_id}


@router.post("/{project_id}/{document_id}/reparse")
async def reparse_document(
    project_id: str,
    document_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Re-parse a document."""
    result = await db.execute(
        select(Document)
        .where(Document.id == document_id)
        .where(Document.project_id == project_id)
    )
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    document.parsing_status = "PENDING"
    await db.commit()

    background_tasks.add_task(parse_document_task, document_id, document.file_path)

    return {"status": "queued", "document_id": document_id}
