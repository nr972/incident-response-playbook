from sqlalchemy import Boolean, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from irp_app.models.base import Base, TimestampMixin


class NoticeTemplate(TimestampMixin, Base):
    __tablename__ = "notice_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    jurisdiction_id: Mapped[int | None] = mapped_column(ForeignKey("jurisdictions.id"))
    template_type: Mapped[str] = mapped_column(
        String(50), index=True
    )  # regulator_notice, individual_notice, internal_doc, privilege_protocol
    name: Mapped[str] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text)
    file_path: Mapped[str] = mapped_column(String(500))
    variables: Mapped[dict | None] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    jurisdiction: Mapped["Jurisdiction | None"] = relationship(back_populates="templates")  # noqa: F821
