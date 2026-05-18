"""SQLAlchemy models: factor_definitions, factor_values."""

import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class FactorDefinition(Base):
    __tablename__ = "factor_definitions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    factor_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    factor_name: Mapped[str] = mapped_column(String(200), nullable=False)
    factor_type: Mapped[str] = mapped_column(String(30), nullable=False)
    direction: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    values: Mapped[list["FactorValue"]] = relationship(back_populates="factor", lazy="selectin")


class FactorValue(Base):
    __tablename__ = "factor_values"
    __table_args__ = (
        Index("ix_factor_values_factor_asset_date", "factor_id", "asset_id", "trade_date", unique=True),
        Index("ix_factor_values_asset_date", "asset_id", "trade_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    factor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("factor_definitions.id"), nullable=False
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False)
    trade_date: Mapped[date] = mapped_column(Date, nullable=False)
    raw_value: Mapped[float | None] = mapped_column(Numeric(18, 6), nullable=True)
    standardized_value: Mapped[float | None] = mapped_column(Numeric(18, 6), nullable=True)
    percentile: Mapped[float | None] = mapped_column(Numeric(8, 4), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    factor: Mapped[FactorDefinition] = relationship(back_populates="values")
