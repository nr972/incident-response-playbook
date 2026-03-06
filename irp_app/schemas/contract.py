from pydantic import BaseModel


class ContractObligationRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    contract_name: str
    counterparty: str
    notification_deadline_hours: int
    notification_method: str
    contact_info: str | None = None
    special_requirements: str | None = None
    is_active: bool


class ContractObligationList(BaseModel):
    items: list[ContractObligationRead]
    total: int
