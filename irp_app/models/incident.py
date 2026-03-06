from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from irp_app.models.base import Base, TimestampMixin


class Incident(TimestampMixin, Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text)
    discovery_date: Mapped[datetime] = mapped_column(DateTime)
    incident_date: Mapped[datetime | None] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(
        String(20), default="draft", index=True
    )  # draft, active, resolved, closed
    encryption_status: Mapped[str] = mapped_column(
        String(20), default="unknown"
    )  # encrypted, unencrypted, partial, unknown
    encryption_key_compromised: Mapped[bool | None] = mapped_column(Boolean)
    risk_of_harm_assessment: Mapped[str | None] = mapped_column(
        String(20)
    )  # high, medium, low, none, not_assessed
    num_individuals: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[str | None] = mapped_column(Text)

    # Relationships
    data_types: Mapped[list["IncidentDataType"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )
    jurisdictions: Mapped[list["IncidentJurisdiction"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )
    contract_obligations: Mapped[list["IncidentContractObligation"]] = relationship(  # noqa: F821
        back_populates="incident", cascade="all, delete-orphan"
    )
    response_plan: Mapped["ResponsePlan | None"] = relationship(  # noqa: F821
        back_populates="incident", cascade="all, delete-orphan", uselist=False
    )


class IncidentDataType(Base):
    __tablename__ = "incident_data_types"

    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), primary_key=True)
    data_type_id: Mapped[int] = mapped_column(ForeignKey("data_types.id"), primary_key=True)

    incident: Mapped["Incident"] = relationship(back_populates="data_types")
    data_type: Mapped["DataType"] = relationship()  # noqa: F821


class IncidentJurisdiction(Base):
    __tablename__ = "incident_jurisdictions"

    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), primary_key=True)
    jurisdiction_id: Mapped[int] = mapped_column(ForeignKey("jurisdictions.id"), primary_key=True)

    incident: Mapped["Incident"] = relationship(back_populates="jurisdictions")
    jurisdiction: Mapped["Jurisdiction"] = relationship()  # noqa: F821
