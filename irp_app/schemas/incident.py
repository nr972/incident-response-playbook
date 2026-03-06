from datetime import datetime

from pydantic import BaseModel, Field


class IncidentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=300)
    description: str | None = None
    discovery_date: datetime
    incident_date: datetime | None = None
    encryption_status: str = Field(default="unknown", pattern="^(encrypted|unencrypted|partial|unknown)$")
    encryption_key_compromised: bool | None = None
    risk_of_harm_assessment: str | None = Field(
        default="not_assessed", pattern="^(high|medium|low|none|not_assessed)$"
    )
    num_individuals: int = Field(ge=0, default=0)
    data_type_codes: list[str] = []
    jurisdiction_codes: list[str] = []
    contract_obligation_ids: list[int] = []
    notes: str | None = None


class IncidentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = None
    discovery_date: datetime | None = None
    incident_date: datetime | None = None
    status: str | None = Field(default=None, pattern="^(draft|active|resolved|closed)$")
    encryption_status: str | None = Field(
        default=None, pattern="^(encrypted|unencrypted|partial|unknown)$"
    )
    encryption_key_compromised: bool | None = None
    risk_of_harm_assessment: str | None = Field(
        default=None, pattern="^(high|medium|low|none|not_assessed)$"
    )
    num_individuals: int | None = Field(default=None, ge=0)
    data_type_codes: list[str] | None = None
    jurisdiction_codes: list[str] | None = None
    contract_obligation_ids: list[int] | None = None
    notes: str | None = None


class IncidentDataTypeRead(BaseModel):
    model_config = {"from_attributes": True}
    code: str
    name: str
    category: str


class IncidentJurisdictionRead(BaseModel):
    model_config = {"from_attributes": True}
    code: str
    name: str
    country: str


class IncidentRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    description: str | None = None
    discovery_date: datetime
    incident_date: datetime | None = None
    status: str
    encryption_status: str
    encryption_key_compromised: bool | None = None
    risk_of_harm_assessment: str | None = None
    num_individuals: int
    notes: str | None = None
    data_types: list[IncidentDataTypeRead] = []
    jurisdictions: list[IncidentJurisdictionRead] = []
    has_plan: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None


class IncidentList(BaseModel):
    items: list[IncidentRead]
    total: int
