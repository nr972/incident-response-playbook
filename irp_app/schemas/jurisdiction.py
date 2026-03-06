from datetime import datetime

from pydantic import BaseModel


class RuleRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    description: str | None = None
    rule_type: str
    priority: int
    conditions: dict
    actions: dict
    is_active: bool


class ExemptionRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    exemption_type: str
    conditions: dict
    effect: str
    description: str | None = None
    statute_reference: str | None = None
    is_active: bool


class DataTypeThresholdRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    data_type_id: int
    data_type_code: str | None = None
    data_type_name: str | None = None
    triggers_notification: bool
    threshold_count: int | None = None
    notes: str | None = None


class JurisdictionSummary(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    code: str
    name: str
    country: str
    subdivision: str | None = None
    statute_name: str
    notification_deadline_hours: int | None = None
    notification_deadline_days: int | None = None
    deadline_trigger: str
    authority_name: str | None = None
    individual_notice_required: bool
    authority_notice_required: bool
    is_active: bool


class JurisdictionDetail(JurisdictionSummary):
    statute_citation: str
    authority_url: str | None = None
    authority_email: str | None = None
    authority_address: str | None = None
    content_requirements: dict | None = None
    special_provisions: str | None = None
    rules: list[RuleRead] = []
    exemptions: list[ExemptionRead] = []
    data_type_thresholds: list[DataTypeThresholdRead] = []
    created_at: datetime | None = None
    updated_at: datetime | None = None


class JurisdictionList(BaseModel):
    items: list[JurisdictionSummary]
    total: int
