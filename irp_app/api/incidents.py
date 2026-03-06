from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from irp_app.db import get_db
from irp_app.schemas.incident import (
    IncidentCreate,
    IncidentList,
    IncidentRead,
    IncidentUpdate,
)
from irp_app.services.incident import (
    create_incident,
    delete_incident,
    get_incident,
    list_incidents,
    update_incident,
)

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


def _to_read(incident) -> IncidentRead:
    return IncidentRead(
        id=incident.id,
        name=incident.name,
        description=incident.description,
        discovery_date=incident.discovery_date,
        incident_date=incident.incident_date,
        status=incident.status,
        encryption_status=incident.encryption_status,
        encryption_key_compromised=incident.encryption_key_compromised,
        risk_of_harm_assessment=incident.risk_of_harm_assessment,
        num_individuals=incident.num_individuals,
        notes=incident.notes,
        data_types=[
            {"code": idt.data_type.code, "name": idt.data_type.name, "category": idt.data_type.category}
            for idt in incident.data_types
        ],
        jurisdictions=[
            {"code": ij.jurisdiction.code, "name": ij.jurisdiction.name, "country": ij.jurisdiction.country}
            for ij in incident.jurisdictions
        ],
        has_plan=incident.response_plan is not None,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
    )


@router.post("", response_model=IncidentRead, status_code=201)
def create(data: IncidentCreate, db: Session = Depends(get_db)) -> IncidentRead:
    incident = create_incident(db, data)
    return _to_read(incident)


@router.get("", response_model=IncidentList)
def list_all(status: str | None = None, db: Session = Depends(get_db)) -> IncidentList:
    incidents = list_incidents(db, status=status)
    items = [_to_read(i) for i in incidents]
    return IncidentList(items=items, total=len(items))


@router.get("/{incident_id}", response_model=IncidentRead)
def get_one(incident_id: int, db: Session = Depends(get_db)) -> IncidentRead:
    incident = get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return _to_read(incident)


@router.put("/{incident_id}", response_model=IncidentRead)
def update(incident_id: int, data: IncidentUpdate, db: Session = Depends(get_db)) -> IncidentRead:
    incident = update_incident(db, incident_id, data)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return _to_read(incident)


@router.delete("/{incident_id}")
def delete(incident_id: int, db: Session = Depends(get_db)) -> dict:
    if not delete_incident(db, incident_id):
        raise HTTPException(status_code=404, detail="Incident not found")
    return {"deleted": True}
