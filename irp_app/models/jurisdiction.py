from sqlalchemy import Boolean, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from irp_app.models.base import Base, TimestampMixin


class Jurisdiction(TimestampMixin, Base):
    __tablename__ = "jurisdictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    country: Mapped[str] = mapped_column(String(10), index=True)
    subdivision: Mapped[str | None] = mapped_column(String(10))
    statute_name: Mapped[str] = mapped_column(String(500))
    statute_citation: Mapped[str] = mapped_column(String(200))
    notification_deadline_hours: Mapped[int | None] = mapped_column(Integer)
    notification_deadline_days: Mapped[int | None] = mapped_column(Integer)
    deadline_trigger: Mapped[str] = mapped_column(
        String(50), default="discovery"
    )  # discovery, determination, reasonable_belief
    authority_name: Mapped[str | None] = mapped_column(String(300))
    authority_url: Mapped[str | None] = mapped_column(String(500))
    authority_email: Mapped[str | None] = mapped_column(String(200))
    authority_address: Mapped[str | None] = mapped_column(Text)
    individual_notice_required: Mapped[bool] = mapped_column(Boolean, default=True)
    authority_notice_required: Mapped[bool] = mapped_column(Boolean, default=True)
    content_requirements: Mapped[dict | None] = mapped_column(JSON)
    special_provisions: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    data_type_thresholds: Mapped[list["JurisdictionDataTypeThreshold"]] = relationship(
        back_populates="jurisdiction", cascade="all, delete-orphan"
    )
    rules: Mapped[list["RuleDefinition"]] = relationship(  # noqa: F821
        back_populates="jurisdiction", cascade="all, delete-orphan"
    )
    exemptions: Mapped[list["Exemption"]] = relationship(  # noqa: F821
        back_populates="jurisdiction", cascade="all, delete-orphan"
    )
    templates: Mapped[list["NoticeTemplate"]] = relationship(  # noqa: F821
        back_populates="jurisdiction"
    )


class JurisdictionDataTypeThreshold(Base):
    __tablename__ = "jurisdiction_data_type_thresholds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    jurisdiction_id: Mapped[int] = mapped_column(ForeignKey("jurisdictions.id"), index=True)
    data_type_id: Mapped[int] = mapped_column(ForeignKey("data_types.id"), index=True)
    triggers_notification: Mapped[bool] = mapped_column(Boolean, default=True)
    threshold_count: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(String(500))

    # Relationships
    jurisdiction: Mapped["Jurisdiction"] = relationship(back_populates="data_type_thresholds")
    data_type: Mapped["DataType"] = relationship(back_populates="jurisdiction_thresholds")  # noqa: F821
