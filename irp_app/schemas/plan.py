from datetime import datetime

from pydantic import BaseModel, Field


class PlanStepRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    step_order: int
    jurisdiction_code: str | None = None
    jurisdiction_name: str | None = None
    action_type: str
    title: str
    description: str | None = None
    deadline: datetime
    deadline_source: str
    statute_reference: str | None = None
    status: str
    exemption_applied: str | None = None
    notes: str | None = None


class PlanStepUpdate(BaseModel):
    status: str = Field(pattern="^(pending|in_progress|completed|waived)$")
    notes: str | None = None


class ResponsePlanRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    incident_id: int
    generated_at: datetime
    summary: str | None = None
    total_steps: int
    earliest_deadline: datetime | None = None
    latest_deadline: datetime | None = None
    steps: list[PlanStepRead] = []
