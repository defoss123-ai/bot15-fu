from __future__ import annotations

from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Pair(Base):
    __tablename__ = "pairs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exchange: Mapped[str] = mapped_column(String(64), nullable=False)
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="STOPPED")
    config_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    autostart: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    pnl_total: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    closed_trades: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Setting(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)


class ApiCredential(Base):
    __tablename__ = "api_credentials"

    exchange: Mapped[str] = mapped_column(String(64), primary_key=True)
    api_key_enc: Mapped[str] = mapped_column(Text, nullable=False)
    api_secret_enc: Mapped[str] = mapped_column(Text, nullable=False)
    password_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_test_ok_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Trade(Base):
    __tablename__ = "trades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pair_id: Mapped[int] = mapped_column(ForeignKey("pairs.id"), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="PAPER")
    pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    opened_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    closed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
