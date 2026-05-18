"""Portfolio and risk database models."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Portfolio(Base):
    __tablename__ = "portfolios"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    portfolio_name: Mapped[str] = mapped_column(String(200), nullable=False)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    base_currency: Mapped[str] = mapped_column(String(10), nullable=False, default="CNY")
    benchmark: Mapped[str | None] = mapped_column(String(50), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    # relationships
    owner = relationship("User", foreign_keys=[owner_id], lazy="selectin")
    positions = relationship("PortfolioPosition", back_populates="portfolio", cascade="all, delete-orphan", lazy="selectin")
    risk_metrics = relationship("RiskMetric", back_populates="portfolio", cascade="all, delete-orphan", lazy="selectin")
    risk_alerts = relationship("RiskAlert", back_populates="portfolio", cascade="all, delete-orphan", lazy="selectin")


class PortfolioPosition(Base):
    __tablename__ = "portfolio_positions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    portfolio_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False)
    trade_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    quantity: Mapped[float | None] = mapped_column(Numeric(16, 4), nullable=True)
    market_value: Mapped[float | None] = mapped_column(Numeric(20, 2), nullable=True)
    weight: Mapped[float | None] = mapped_column(Numeric(8, 6), nullable=True)
    cost_basis: Mapped[float | None] = mapped_column(Numeric(20, 2), nullable=True)

    # relationships
    portfolio = relationship("Portfolio", back_populates="positions")
    asset = relationship("Asset", lazy="selectin")


class RiskMetric(Base):
    __tablename__ = "risk_metrics"
    __table_args__ = (
        UniqueConstraint("portfolio_id", "metric_date", name="uq_portfolio_metric_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    portfolio_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    metric_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    volatility: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    max_drawdown: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    var_95: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    cvar_95: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    beta: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    sharpe: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    concentration: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    leverage: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    # relationships
    portfolio = relationship("Portfolio", back_populates="risk_metrics")


class RiskAlert(Base):
    __tablename__ = "risk_alerts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    portfolio_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    alert_type: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, default="yellow")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    metric_value: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    threshold: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    # relationships
    portfolio = relationship("Portfolio", back_populates="risk_alerts")
    resolver = relationship("User", foreign_keys=[resolved_by], lazy="selectin")
