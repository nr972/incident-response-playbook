from pydantic import BaseModel


class TemplateInfo(BaseModel):
    template_type: str
    name: str
    available: bool


class DocumentRequest(BaseModel):
    incident_id: int
    template_type: str
    overrides: dict[str, str] | None = None
