"""Project API endpoints."""
from typing import List, Optional
from uuid import uuid4
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import get_db
from ..models import Project, Document, FieldExtraction, ProjectStatus, ReviewStatus
from ..schemas import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectListResponse,
    ProjectStatusResponse,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse)
async def create_project(
    data: ProjectCreate,
    db: AsyncSession = Depends(get_db)
) -> ProjectResponse:
    """Create a new review project."""
    project = Project(
        id=str(uuid4()),
        name=data.name,
        description=data.description,
        template_id=data.template_id,
        status=ProjectStatus.CREATED.value,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)

    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        status=project.status,
        template_id=project.template_id,
        document_count=0,
        extraction_count=0,
        created_at=project.created_at,
        updated_at=project.updated_at
    )


@router.get("", response_model=ProjectListResponse)
async def list_projects(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
) -> ProjectListResponse:
    """List all projects."""
    # Count total
    count_result = await db.execute(select(func.count(Project.id)))
    total = count_result.scalar()

    # Get projects with document counts
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.documents))
        .order_by(Project.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    projects = result.scalars().all()

    project_responses = []
    for p in projects:
        # Count extractions
        ext_result = await db.execute(
            select(func.count(FieldExtraction.id))
            .join(Document)
            .where(Document.project_id == p.id)
        )
        ext_count = ext_result.scalar() or 0

        project_responses.append(ProjectResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            status=p.status,
            template_id=p.template_id,
            document_count=len(p.documents),
            extraction_count=ext_count,
            created_at=p.created_at,
            updated_at=p.updated_at
        ))

    return ProjectListResponse(projects=project_responses, total=total)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> ProjectResponse:
    """Get project details."""
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.documents))
        .where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Count extractions
    ext_result = await db.execute(
        select(func.count(FieldExtraction.id))
        .join(Document)
        .where(Document.project_id == project_id)
    )
    ext_count = ext_result.scalar() or 0

    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        status=project.status,
        template_id=project.template_id,
        document_count=len(project.documents),
        extraction_count=ext_count,
        created_at=project.created_at,
        updated_at=project.updated_at
    )


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    data: ProjectUpdate,
    db: AsyncSession = Depends(get_db)
) -> ProjectResponse:
    """Update project settings."""
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.documents))
        .where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if data.name is not None:
        project.name = data.name
    if data.description is not None:
        project.description = data.description
    if data.template_id is not None:
        project.template_id = data.template_id

    project.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(project)

    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        status=project.status,
        template_id=project.template_id,
        document_count=len(project.documents),
        extraction_count=0,
        created_at=project.created_at,
        updated_at=project.updated_at
    )


@router.get("/{project_id}/status", response_model=ProjectStatusResponse)
async def get_project_status(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> ProjectStatusResponse:
    """Get project processing status."""
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Count documents
    doc_result = await db.execute(
        select(Document).where(Document.project_id == project_id)
    )
    documents = list(doc_result.scalars().all())
    docs_total = len(documents)
    docs_parsed = sum(1 for d in documents if d.parsing_status == "COMPLETED")

    # Count extractions
    ext_result = await db.execute(
        select(FieldExtraction)
        .join(Document)
        .where(Document.project_id == project_id)
    )
    extractions = list(ext_result.scalars().all())
    ext_total = len(extractions)
    ext_completed = sum(1 for e in extractions if e.extraction_status == "COMPLETED")
    ext_pending_review = sum(1 for e in extractions if e.review_status == ReviewStatus.PENDING.value)

    # Determine message
    if docs_total == 0:
        message = "No documents uploaded"
    elif docs_parsed < docs_total:
        message = f"Parsing documents ({docs_parsed}/{docs_total})"
    elif ext_total == 0:
        message = "Ready for extraction"
    elif ext_completed < ext_total:
        message = f"Extracting fields ({ext_completed}/{ext_total})"
    elif ext_pending_review > 0:
        message = f"{ext_pending_review} fields pending review"
    else:
        message = "All extractions reviewed"

    return ProjectStatusResponse(
        project_id=project_id,
        status=project.status,
        documents_total=docs_total,
        documents_parsed=docs_parsed,
        extractions_total=ext_total,
        extractions_completed=ext_completed,
        extractions_pending_review=ext_pending_review,
        message=message
    )


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Delete a project and all associated data."""
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    await db.delete(project)
    await db.commit()

    return {"status": "deleted", "project_id": project_id}
