from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from irp_app.models.base import Base


class ResponsePlan(Base):
    __tablename__ = "response_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), unique=True, index=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    summary: Mapped[str | None] = mapped_column(Text)
    total_steps: Mapped[int] = mapped_column(Integer, default=0)
    earliest_deadline: Mapped[datetime | None] = mapped_column(DateTime)
    latest_deadline: Mapped[datetime | None] = mapped_column(DateTime)

    # Relationships
    incident: Mapped["Incident"] = relationship(back_populates="response_plan")  # noqa: F821
    steps: Mapped[list["PlanStep"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan", order_by="PlanStep.step_order"
    )


class PlanStep(Base):
    __tablename__ = "plan_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("response_plans.id"), index=True)
    step_order: Mapped[int] = mapped_column(Integer)
    jurisdiction_id: Mapped[int | None] = mapped_column(ForeignKey("jurisdictions.id"))
    action_type: Mapped[str] = mapped_column(
        String(50), index=True
    )  # notify_authority, notify_individuals, internal_doc, privilege_review, contract_review, risk_assessment
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[str | None] = mapped_column(Text)
    deadline: Mapped[datetime] = mapped_column(DateTime)
    deadline_source: Mapped[str] = mapped_column(String(20))  # statute, contract, best_practice
    statute_reference: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(
        String(20), default="pending"
    )  # pending, in_progress, completed, waived
    exemption_applied: Mapped[str | None] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(Text)

    # Relationships
    plan: Mapped["ResponsePlan"] = relationship(back_populates="steps")
    jurisdiction: Mapped["Jurisdiction | None"] = relationship()  # noqa: F821
