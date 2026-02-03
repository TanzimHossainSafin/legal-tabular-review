"""Field Template API endpoints."""
from typing import List
from uuid import uuid4
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import FieldTemplate
from ..schemas import TemplateCreate, TemplateUpdate, TemplateResponse

router = APIRouter(prefix="/templates", tags=["templates"])


# Default legal contract template
DEFAULT_LEGAL_TEMPLATE = {
    "name": "Legal Contract - Default",
    "description": "Standard template for extracting key fields from legal contracts",
    "fields": [
        {
            "field_id": "parties",
            "field_name": "Parties",
            "field_type": "string",
            "required": True,
            "description": "Names of all parties to the agreement",
            "extraction_hints": "Look for 'between', 'by and between', or party definitions at the start"
        },
        {
            "field_id": "effective_date",
            "field_name": "Effective Date",
            "field_type": "date",
            "required": True,
            "description": "Date when the agreement becomes effective",
            "extraction_hints": "Look for 'effective date', 'as of', 'dated'"
        },
        {
            "field_id": "term_duration",
            "field_name": "Term/Duration",
            "field_type": "duration",
            "required": False,
            "description": "Length of the agreement term",
            "extraction_hints": "Look in 'Term' or 'Duration' section"
        },
        {
            "field_id": "governing_law",
            "field_name": "Governing Law",
            "field_type": "string",
            "required": False,
            "description": "Jurisdiction governing the agreement",
            "extraction_hints": "Look for 'governed by', 'laws of'"
        },
        {
            "field_id": "dispute_resolution",
            "field_name": "Dispute Resolution",
            "field_type": "enum",
            "required": False,
            "description": "Method for resolving disputes",
            "valid_values": ["Litigation", "Arbitration", "Mediation", "Negotiation"],
            "extraction_hints": "Look in 'Dispute Resolution' or 'Arbitration' section"
        },
        {
            "field_id": "termination_clause",
            "field_name": "Termination Clause",
            "field_type": "string",
            "required": False,
            "description": "Conditions for terminating the agreement",
            "extraction_hints": "Look in 'Termination' section"
        },
        {
            "field_id": "liability_cap",
            "field_name": "Liability Cap",
            "field_type": "currency",
            "required": False,
            "description": "Maximum liability amount",
            "extraction_hints": "Look in 'Limitation of Liability' section"
        },
        {
            "field_id": "confidentiality",
            "field_name": "Confidentiality Terms",
            "field_type": "string",
            "required": False,
            "description": "Confidentiality obligations",
            "extraction_hints": "Look for 'Confidential Information' or 'NDA' sections"
        }
    ]
}


@router.post("", response_model=TemplateResponse)
async def create_template(
    data: TemplateCreate,
    db: AsyncSession = Depends(get_db)
) -> TemplateResponse:
    """Create a new field template."""
    template = FieldTemplate(
        id=str(uuid4()),
        name=data.name,
        description=data.description,
        version=1,
        fields=[f.model_dump() for f in data.fields],
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)

    return TemplateResponse(
        id=template.id,
        name=template.name,
        description=template.description,
        version=template.version,
        fields=template.fields,
        created_at=template.created_at,
        updated_at=template.updated_at
    )


@router.get("", response_model=List[TemplateResponse])
async def list_templates(
    db: AsyncSession = Depends(get_db)
) -> List[TemplateResponse]:
    """List all field templates."""
    result = await db.execute(
        select(FieldTemplate).order_by(FieldTemplate.created_at.desc())
    )
    templates = list(result.scalars().all())

    return [
        TemplateResponse(
            id=t.id,
            name=t.name,
            description=t.description,
            version=t.version,
            fields=t.fields,
            created_at=t.created_at,
            updated_at=t.updated_at
        )
        for t in templates
    ]


@router.get("/default", response_model=TemplateResponse)
async def get_default_template(
    db: AsyncSession = Depends(get_db)
) -> TemplateResponse:
    """Get or create the default legal contract template."""
    # Check if default exists
    result = await db.execute(
        select(FieldTemplate).where(FieldTemplate.name == DEFAULT_LEGAL_TEMPLATE["name"])
    )
    template = result.scalar_one_or_none()

    if not template:
        # Create default template
        template = FieldTemplate(
            id=str(uuid4()),
            name=DEFAULT_LEGAL_TEMPLATE["name"],
            description=DEFAULT_LEGAL_TEMPLATE["description"],
            version=1,
            fields=DEFAULT_LEGAL_TEMPLATE["fields"],
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(template)
        await db.commit()
        await db.refresh(template)

    return TemplateResponse(
        id=template.id,
        name=template.name,
        description=template.description,
        version=template.version,
        fields=template.fields,
        created_at=template.created_at,
        updated_at=template.updated_at
    )


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: str,
    db: AsyncSession = Depends(get_db)
) -> TemplateResponse:
    """Get template details."""
    result = await db.execute(
        select(FieldTemplate).where(FieldTemplate.id == template_id)
    )
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    return TemplateResponse(
        id=template.id,
        name=template.name,
        description=template.description,
        version=template.version,
        fields=template.fields,
        created_at=template.created_at,
        updated_at=template.updated_at
    )


@router.put("/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: str,
    data: TemplateUpdate,
    db: AsyncSession = Depends(get_db)
) -> TemplateResponse:
    """Update a field template (creates new version)."""
    result = await db.execute(
        select(FieldTemplate).where(FieldTemplate.id == template_id)
    )
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    # Update fields increment version
    if data.name is not None:
        template.name = data.name
    if data.description is not None:
        template.description = data.description
    if data.fields is not None:
        template.fields = [f.model_dump() for f in data.fields]
        template.version += 1

    template.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(template)

    return TemplateResponse(
        id=template.id,
        name=template.name,
        description=template.description,
        version=template.version,
        fields=template.fields,
        created_at=template.created_at,
        updated_at=template.updated_at
    )


@router.delete("/{template_id}")
async def delete_template(
    template_id: str,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Delete a template."""
    result = await db.execute(
        select(FieldTemplate).where(FieldTemplate.id == template_id)
    )
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    await db.delete(template)
    await db.commit()

    return {"status": "deleted", "template_id": template_id}
