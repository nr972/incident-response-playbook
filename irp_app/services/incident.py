from sqlalchemy.orm import Session, joinedload

from irp_app.models import (
    ContractObligation,
    DataType,
    Incident,
    IncidentContractObligation,
    IncidentDataType,
    IncidentJurisdiction,
    Jurisdiction,
)
from irp_app.schemas.incident import IncidentCreate, IncidentUpdate


def _resolve_data_types(db: Session, codes: list[str]) -> list[DataType]:
    if not codes:
        return []
    return db.query(DataType).filter(DataType.code.in_(codes)).all()


def _resolve_jurisdictions(db: Session, codes: list[str]) -> list[Jurisdiction]:
    if not codes:
        return []
    return db.query(Jurisdiction).filter(Jurisdiction.code.in_(codes)).all()


def _resolve_contract_obligations(db: Session, ids: list[int]) -> list[ContractObligation]:
    if not ids:
        return []
    return db.query(ContractObligation).filter(ContractObligation.id.in_(ids)).all()


def _eager_query(db: Session):
    return db.query(Incident).options(
        joinedload(Incident.data_types).joinedload(IncidentDataType.data_type),
        joinedload(Incident.jurisdictions).joinedload(IncidentJurisdiction.jurisdiction),
        joinedload(Incident.contract_obligations),
        joinedload(Incident.response_plan),
    )


def create_incident(db: Session, data: IncidentCreate) -> Incident:
    incident = Incident(
        name=data.name,
        description=data.description,
        discovery_date=data.discovery_date,
        incident_date=data.incident_date,
        encryption_status=data.encryption_status,
        encryption_key_compromised=data.encryption_key_compromised,
        risk_of_harm_assessment=data.risk_of_harm_assessment,
        num_individuals=data.num_individuals,
        notes=data.notes,
    )
    db.add(incident)
    db.flush()

    for dt in _resolve_data_types(db, data.data_type_codes):
        db.add(IncidentDataType(incident_id=incident.id, data_type_id=dt.id))

    for j in _resolve_jurisdictions(db, data.jurisdiction_codes):
        db.add(IncidentJurisdiction(incident_id=incident.id, jurisdiction_id=j.id))

    for co in _resolve_contract_obligations(db, data.contract_obligation_ids):
        db.add(IncidentContractObligation(incident_id=incident.id, contract_obligation_id=co.id))

    db.commit()
    return get_incident(db, incident.id)


def get_incident(db: Session, incident_id: int) -> Incident | None:
    return _eager_query(db).filter(Incident.id == incident_id).first()


def list_incidents(db: Session, status: str | None = None) -> list[Incident]:
    query = _eager_query(db)
    if status:
        query = query.filter(Incident.status == status)
    return query.order_by(Incident.id.desc()).all()


def update_incident(db: Session, incident_id: int, data: IncidentUpdate) -> Incident | None:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        return None

    update_data = data.model_dump(exclude_unset=True)

    # Handle M2M replacements separately
    data_type_codes = update_data.pop("data_type_codes", None)
    jurisdiction_codes = update_data.pop("jurisdiction_codes", None)
    contract_obligation_ids = update_data.pop("contract_obligation_ids", None)

    for field, value in update_data.items():
        setattr(incident, field, value)

    if data_type_codes is not None:
        db.query(IncidentDataType).filter(IncidentDataType.incident_id == incident_id).delete()
        for dt in _resolve_data_types(db, data_type_codes):
            db.add(IncidentDataType(incident_id=incident_id, data_type_id=dt.id))

    if jurisdiction_codes is not None:
        db.query(IncidentJurisdiction).filter(IncidentJurisdiction.incident_id == incident_id).delete()
        for j in _resolve_jurisdictions(db, jurisdiction_codes):
            db.add(IncidentJurisdiction(incident_id=incident_id, jurisdiction_id=j.id))

    if contract_obligation_ids is not None:
        db.query(IncidentContractObligation).filter(
            IncidentContractObligation.incident_id == incident_id
        ).delete()
        for co in _resolve_contract_obligations(db, contract_obligation_ids):
            db.add(IncidentContractObligation(incident_id=incident_id, contract_obligation_id=co.id))

    db.commit()
    return get_incident(db, incident_id)


def delete_incident(db: Session, incident_id: int) -> bool:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        return False
    db.delete(incident)
    db.commit()
    return True
