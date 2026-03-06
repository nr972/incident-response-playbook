from sqlalchemy import Boolean, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from irp_app.models.base import Base, TimestampMixin


class Exemption(TimestampMixin, Base):
    __tablename__ = "exemptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    jurisdiction_id: Mapped[int] = mapped_column(ForeignKey("jurisdictions.id"), index=True)
    name: Mapped[str] = mapped_column(String(300))
    exemption_type: Mapped[str] = mapped_column(
        String(50), index=True
    )  # encryption_safe_harbor, small_number, risk_of_harm, good_faith_acquisition
    conditions: Mapped[dict] = mapped_column(JSON, default=dict)
    effect: Mapped[str] = mapped_column(
        String(50)
    )  # full_exemption, authority_only, delayed_notification, reduced_content
    description: Mapped[str | None] = mapped_column(Text)
    statute_reference: Mapped[str | None] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    jurisdiction: Mapped["Jurisdiction"] = relationship(back_populates="exemptions")  # noqa: F821
