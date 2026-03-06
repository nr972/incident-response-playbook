from pydantic import BaseModel


class DataTypeRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    code: str
    name: str
    category: str
    sensitivity_level: int
    description: str | None = None


class DataTypeList(BaseModel):
    items: list[DataTypeRead]
    total: int
