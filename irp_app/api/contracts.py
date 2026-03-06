from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from irp_app.db import get_db
from irp_app.models import ContractObligation
from irp_app.schemas.contract import ContractObligationList, ContractObligationRead

router = APIRouter(prefix="/api/contract-obligations", tags=["contracts"])


@router.get("", response_model=ContractObligationList)
def list_contract_obligations(
    active_only: bool = True,
    db: Session = Depends(get_db),
) -> ContractObligationList:
    query = db.query(ContractObligation)
    if active_only:
        query = query.filter(ContractObligation.is_active.is_(True))
    query = query.order_by(ContractObligation.counterparty)
    obligations = query.all()
    return ContractObligationList(
        items=[ContractObligationRead.model_validate(o) for o in obligations],
        total=len(obligations),
    )
