from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from irp_app.models.base import Base, TimestampMixin


class ContractObligation(TimestampMixin, Base):
    __tablename__ = "contract_obligations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    contract_name: Mapped[str] = mapped_column(String(300))
    counterparty: Mapped[str] = mapped_column(String(300))
    notification_deadline_hours: Mapped[int] = mapped_column(Integer)
    notification_method: Mapped[str] = mapped_column(String(50))  # email, written, portal
    contact_info: Mapped[str | None] = mapped_column(Text)
    special_requirements: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class IncidentContractObligation(Base):
    __tablename__ = "incident_contract_obligations"

    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), primary_key=True)
    contract_obligation_id: Mapped[int] = mapped_column(
        ForeignKey("contract_obligations.id"), primary_key=True
    )

    incident: Mapped["Incident"] = relationship(back_populates="contract_obligations")  # noqa: F821
    contract_obligation: Mapped["ContractObligation"] = relationship()
