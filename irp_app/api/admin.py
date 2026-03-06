"""Admin endpoints for managing jurisdictions, rules, and LLM extraction."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from irp_app.config import settings
from irp_app.db import get_db
from irp_app.models import (
    DataType,
    Exemption,
    Jurisdiction,
    JurisdictionDataTypeThreshold,
    RuleDefinition,
)

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _check_admin():
    if not settings.ADMIN_ENABLED:
        raise HTTPException(status_code=403, detail="Admin features are disabled")


# --- Schemas ---

class ExtractionRequest(BaseModel):
    statute_text: str


class ReviewRequest(BaseModel):
    extraction: dict
    statute_text: str


class JurisdictionCreate(BaseModel):
    code: str
    name: str
    country: str
    subdivision: str | None = None
    statute_name: str
    statute_citation: str
    notification_deadline_hours: int | None = None
    notification_deadline_days: int | None = None
    deadline_trigger: str = "discovery"
    authority_name: str | None = None
    authority_url: str | None = None
    authority_email: str | None = None
    authority_address: str | None = None
    individual_notice_required: bool = True
    authority_notice_required: bool = True
    content_requirements: dict | None = None
    special_provisions: str | None = None


class RuleCreate(BaseModel):
    name: str
    rule_type: str = "notification"
    priority: int = 50
    conditions: dict = {}
    actions: dict = {}


class ExemptionCreate(BaseModel):
    name: str
    exemption_type: str
    conditions: dict = {}
    effect: str = "full_exemption"
    description: str | None = None
    statute_reference: str | None = None


class ThresholdCreate(BaseModel):
    data_type_code: str
    triggers_notification: bool = True
    threshold_count: int | None = None
    notes: str | None = None


class SaveExtractionRequest(BaseModel):
    """Save a reviewed extraction to the database."""
    jurisdiction: JurisdictionCreate
    rules: list[RuleCreate] = []
    exemptions: list[ExemptionCreate] = []
    data_type_thresholds: list[ThresholdCreate] = []


# --- LLM Endpoints ---

@router.post("/extract")
def extract_statute(req: ExtractionRequest):
    """Extract jurisdiction data from statute text using LLM."""
    _check_admin()
    if not settings.ANTHROPIC_API_KEY:
        raise HTTPException(
            status_code=400,
            detail="ANTHROPIC_API_KEY not configured. Set it in .env to use LLM features.",
        )

    from irp_app.services.llm_extraction import extract_from_statute
    try:
        result = extract_from_statute(req.statute_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {e}")
    return result


@router.post("/review")
def review_extraction(req: ReviewRequest):
    """Review an extraction for accuracy using LLM."""
    _check_admin()
    if not settings.ANTHROPIC_API_KEY:
        raise HTTPException(
            status_code=400,
            detail="ANTHROPIC_API_KEY not configured. Set it in .env to use LLM features.",
        )

    from irp_app.services.llm_extraction import review_extraction
    try:
        result = review_extraction(req.extraction, req.statute_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Review failed: {e}")
    return result


# --- CRUD Endpoints ---

@router.post("/jurisdictions")
def create_jurisdiction(req: SaveExtractionRequest, db: Session = Depends(get_db)):
    """Save a jurisdiction with its rules, exemptions, and thresholds."""
    _check_admin()

    # Check for duplicate
    existing = db.query(Jurisdiction).filter(Jurisdiction.code == req.jurisdiction.code.upper()).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Jurisdiction '{req.jurisdiction.code}' already exists (id={existing.id})",
        )

    # Create jurisdiction
    j = Jurisdiction(**req.jurisdiction.model_dump())
    j.code = j.code.upper()
    db.add(j)
    db.flush()

    # Create rules
    for rule in req.rules:
        db.add(RuleDefinition(jurisdiction_id=j.id, **rule.model_dump()))

    # Create exemptions
    for exemption in req.exemptions:
        db.add(Exemption(jurisdiction_id=j.id, **exemption.model_dump()))

    # Create thresholds
    for threshold in req.data_type_thresholds:
        dt = db.query(DataType).filter(DataType.code == threshold.data_type_code).first()
        if not dt:
            continue  # Skip unknown data types
        db.add(JurisdictionDataTypeThreshold(
            jurisdiction_id=j.id,
            data_type_id=dt.id,
            triggers_notification=threshold.triggers_notification,
            threshold_count=threshold.threshold_count,
            notes=threshold.notes,
        ))

    db.commit()
    db.refresh(j)
    return {"id": j.id, "code": j.code, "name": j.name, "message": "Jurisdiction created successfully"}


@router.put("/jurisdictions/{code}")
def update_jurisdiction(code: str, req: JurisdictionCreate, db: Session = Depends(get_db)):
    """Update an existing jurisdiction."""
    _check_admin()

    j = db.query(Jurisdiction).filter(Jurisdiction.code == code.upper()).first()
    if not j:
        raise HTTPException(status_code=404, detail=f"Jurisdiction '{code}' not found")

    for key, value in req.model_dump(exclude_unset=True).items():
        setattr(j, key, value)

    db.commit()
    db.refresh(j)
    return {"id": j.id, "code": j.code, "name": j.name, "message": "Jurisdiction updated successfully"}


@router.delete("/jurisdictions/{code}")
def delete_jurisdiction(code: str, db: Session = Depends(get_db)):
    """Delete a jurisdiction and all related data."""
    _check_admin()

    j = db.query(Jurisdiction).filter(Jurisdiction.code == code.upper()).first()
    if not j:
        raise HTTPException(status_code=404, detail=f"Jurisdiction '{code}' not found")

    # Delete related data
    db.query(RuleDefinition).filter(RuleDefinition.jurisdiction_id == j.id).delete()
    db.query(Exemption).filter(Exemption.jurisdiction_id == j.id).delete()
    db.query(JurisdictionDataTypeThreshold).filter(
        JurisdictionDataTypeThreshold.jurisdiction_id == j.id
    ).delete()
    db.delete(j)
    db.commit()
    return {"message": f"Jurisdiction '{code}' deleted"}
