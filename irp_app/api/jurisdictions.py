from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from irp_app.db import get_db
from irp_app.models import Jurisdiction
from irp_app.schemas.jurisdiction import (
    DataTypeThresholdRead,
    JurisdictionDetail,
    JurisdictionList,
    JurisdictionSummary,
)

router = APIRouter(prefix="/api/jurisdictions", tags=["jurisdictions"])


@router.get("", response_model=JurisdictionList)
def list_jurisdictions(
    country: str | None = None,
    search: str | None = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
) -> JurisdictionList:
    query = db.query(Jurisdiction)
    if active_only:
        query = query.filter(Jurisdiction.is_active.is_(True))
    if country:
        query = query.filter(Jurisdiction.country == country.upper())
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            Jurisdiction.name.ilike(pattern) | Jurisdiction.code.ilike(pattern)
        )
    query = query.order_by(Jurisdiction.country, Jurisdiction.name)
    jurisdictions = query.all()
    return JurisdictionList(
        items=[JurisdictionSummary.model_validate(j) for j in jurisdictions],
        total=len(jurisdictions),
    )


@router.get("/{code}", response_model=JurisdictionDetail)
def get_jurisdiction(code: str, db: Session = Depends(get_db)) -> JurisdictionDetail:
    jurisdiction = (
        db.query(Jurisdiction)
        .options(
            joinedload(Jurisdiction.rules),
            joinedload(Jurisdiction.exemptions),
            joinedload(Jurisdiction.data_type_thresholds),
        )
        .filter(Jurisdiction.code == code.upper())
        .first()
    )
    if not jurisdiction:
        raise HTTPException(status_code=404, detail=f"Jurisdiction '{code}' not found")

    detail = JurisdictionDetail.model_validate(jurisdiction)
    # Enrich thresholds with data type info
    detail.data_type_thresholds = [
        DataTypeThresholdRead(
            id=t.id,
            data_type_id=t.data_type_id,
            data_type_code=t.data_type.code if t.data_type else None,
            data_type_name=t.data_type.name if t.data_type else None,
            triggers_notification=t.triggers_notification,
            threshold_count=t.threshold_count,
            notes=t.notes,
        )
        for t in jurisdiction.data_type_thresholds
    ]
    return detail
