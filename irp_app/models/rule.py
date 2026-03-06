from sqlalchemy import Boolean, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from irp_app.models.base import Base, TimestampMixin


class RuleDefinition(TimestampMixin, Base):
    __tablename__ = "rule_definitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    jurisdiction_id: Mapped[int] = mapped_column(ForeignKey("jurisdictions.id"), index=True)
    name: Mapped[str] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text)
    rule_type: Mapped[str] = mapped_column(
        String(50), index=True
    )  # notification, content_requirement, reporting
    priority: Mapped[int] = mapped_column(Integer, default=0)  # higher = evaluated first
    conditions: Mapped[dict] = mapped_column(JSON, default=dict)
    actions: Mapped[dict] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    jurisdiction: Mapped["Jurisdiction"] = relationship(back_populates="rules")  # noqa: F821
