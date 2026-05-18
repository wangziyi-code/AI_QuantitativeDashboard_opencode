"""Strategy and backtest database models."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class StrategyDefinition(Base):
    __tablename__ = "strategy_definitions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    strategy_name: Mapped[str] = mapped_column(String(200), nullable=False)
    strategy_type: Mapped[str] = mapped_column(String(50), nullable=False, default="multi_factor")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    universe: Mapped[str | None] = mapped_column(String(100), nullable=True)
    config_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # relationships
    owner = relationship("User", foreign_keys=[owner_id], lazy="selectin")
    backtests = relationship("BacktestResult", back_populates="strategy", lazy="selectin")


class BacktestResult(Base):
    __tablename__ = "backtest_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    strategy_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("strategy_definitions.id", ondelete="CASCADE"), nullable=False)
    start_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    end_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    initial_capital: Mapped[float] = mapped_column(Numeric(20, 2), nullable=False)
    config_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    annual_return: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    cumulative_return: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    max_drawdown: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    volatility: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    sharpe: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    sortino: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    win_rate: Mapped[float | None] = mapped_column(Numeric(6, 4), nullable=True)
    turnover: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    var_95: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    cvar_95: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="queued")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    # relationships
    strategy = relationship("StrategyDefinition", back_populates="backtests")
    nav_records = relationship("BacktestNAV", back_populates="backtest", cascade="all, delete-orphan", lazy="selectin")
    positions = relationship("BacktestPosition", back_populates="backtest", cascade="all, delete-orphan", lazy="selectin")


class BacktestNAV(Base):
    __tablename__ = "backtest_nav"
    __table_args__ = (
        UniqueConstraint("backtest_id", "trade_date", name="uq_backtest_nav_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    backtest_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("backtest_results.id", ondelete="CASCADE"), nullable=False)
    trade_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    nav: Mapped[float | None] = mapped_column(Numeric(16, 6), nullable=True)
    benchmark_nav: Mapped[float | None] = mapped_column(Numeric(16, 6), nullable=True)
    daily_return: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    benchmark_return: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    drawdown: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)

    backtest = relationship("BacktestResult", back_populates="nav_records")


class BacktestPosition(Base):
    __tablename__ = "backtest_positions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    backtest_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("backtest_results.id", ondelete="CASCADE"), nullable=False)
    trade_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False)
    weight: Mapped[float | None] = mapped_column(Numeric(8, 6), nullable=True)
    quantity: Mapped[float | None] = mapped_column(Numeric(16, 4), nullable=True)
    market_value: Mapped[float | None] = mapped_column(Numeric(20, 2), nullable=True)

    backtest = relationship("BacktestResult", back_populates="positions")
    asset = relationship("Asset", lazy="selectin")
