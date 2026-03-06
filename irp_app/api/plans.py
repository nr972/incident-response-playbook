from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from irp_app.db import get_db
from irp_app.models import Incident, PlanStep, ResponsePlan
from irp_app.rules.engine import generate_plan
from irp_app.schemas.plan import PlanStepRead, PlanStepUpdate, ResponsePlanRead

router = APIRouter(prefix="/api/incidents", tags=["plans"])


@router.post("/{incident_id}/generate-plan", response_model=ResponsePlanRead)
def create_plan(incident_id: int, db: Session = Depends(get_db)) -> ResponsePlanRead:
    incident = (
        db.query(Incident)
        .options(
            joinedload(Incident.data_types),
            joinedload(Incident.jurisdictions),
            joinedload(Incident.contract_obligations),
        )
        .filter(Incident.id == incident_id)
        .first()
    )
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    plan = generate_plan(db, incident)
    return _plan_to_response(plan)


@router.get("/{incident_id}/plan", response_model=ResponsePlanRead)
def get_plan(incident_id: int, db: Session = Depends(get_db)) -> ResponsePlanRead:
    plan = (
        db.query(ResponsePlan)
        .options(joinedload(ResponsePlan.steps).joinedload(PlanStep.jurisdiction))
        .filter(ResponsePlan.incident_id == incident_id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="No plan found for this incident")
    return _plan_to_response(plan)


@router.put("/{incident_id}/plan/steps/{step_id}", response_model=PlanStepRead)
def update_step(
    incident_id: int,
    step_id: int,
    data: PlanStepUpdate,
    db: Session = Depends(get_db),
) -> PlanStepRead:
    step = (
        db.query(PlanStep)
        .join(ResponsePlan)
        .filter(ResponsePlan.incident_id == incident_id, PlanStep.id == step_id)
        .first()
    )
    if not step:
        raise HTTPException(status_code=404, detail="Plan step not found")

    step.status = data.status
    if data.notes is not None:
        step.notes = data.notes
    db.commit()
    db.refresh(step)
    return _step_to_response(step)


def _plan_to_response(plan: ResponsePlan) -> ResponsePlanRead:
    return ResponsePlanRead(
        id=plan.id,
        incident_id=plan.incident_id,
        generated_at=plan.generated_at,
        summary=plan.summary,
        total_steps=plan.total_steps,
        earliest_deadline=plan.earliest_deadline,
        latest_deadline=plan.latest_deadline,
        steps=[_step_to_response(s) for s in plan.steps],
    )


def _step_to_response(step: PlanStep) -> PlanStepRead:
    return PlanStepRead(
        id=step.id,
        step_order=step.step_order,
        jurisdiction_code=step.jurisdiction.code if step.jurisdiction else None,
        jurisdiction_name=step.jurisdiction.name if step.jurisdiction else None,
        action_type=step.action_type,
        title=step.title,
        description=step.description,
        deadline=step.deadline,
        deadline_source=step.deadline_source,
        statute_reference=step.statute_reference,
        status=step.status,
        exemption_applied=step.exemption_applied,
        notes=step.notes,
    )
