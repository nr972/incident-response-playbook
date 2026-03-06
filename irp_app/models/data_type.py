from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from irp_app.models.base import Base


class DataType(Base):
    __tablename__ = "data_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(
        String(50), index=True
    )  # PII, PHI, Financial, Credentials, Biometric
    sensitivity_level: Mapped[int] = mapped_column(Integer, default=3)  # 1-5
    description: Mapped[str | None] = mapped_column(Text)

    # Relationships
    jurisdiction_thresholds: Mapped[list["JurisdictionDataTypeThreshold"]] = relationship(  # noqa: F821
        back_populates="data_type"
    )
