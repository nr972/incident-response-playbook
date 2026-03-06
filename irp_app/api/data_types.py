from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from irp_app.db import get_db
from irp_app.models import DataType
from irp_app.schemas.data_type import DataTypeList, DataTypeRead

router = APIRouter(prefix="/api/data-types", tags=["data-types"])


@router.get("", response_model=DataTypeList)
def list_data_types(
    category: str | None = None,
    db: Session = Depends(get_db),
) -> DataTypeList:
    query = db.query(DataType)
    if category:
        query = query.filter(DataType.category == category)
    query = query.order_by(DataType.category, DataType.name)
    data_types = query.all()
    return DataTypeList(
        items=[DataTypeRead.model_validate(dt) for dt in data_types],
        total=len(data_types),
    )
