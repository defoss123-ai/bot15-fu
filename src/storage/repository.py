from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select

from .db import Base, SessionLocal, engine
from .models import ApiCredential, Pair, Setting, Trade

PAIR_STATUSES = {"STOPPED", "RUNNING", "WAITING_SLOT", "IN_POSITION", "ERROR"}


@dataclass(slots=True)
class PairDTO:
    id: int
    exchange: str
    symbol: str
    status: str
    config_json: str
    autostart: bool
    pnl_total: float
    closed_trades: int


@dataclass(slots=True)
class ApiCredentialDTO:
    exchange: str
    api_key_enc: str
    api_secret_enc: str
    password_enc: str | None
    last_test_ok_at: datetime | None


@dataclass(slots=True)
class DailyStatDTO:
    date: str
    trades: int
    pnl: float


class Repository:
    def __init__(self) -> None:
        Base.metadata.create_all(bind=engine)

    def _pair_to_dto(self, p: Pair) -> PairDTO:
        return PairDTO(p.id, p.exchange, p.symbol, p.status, p.config_json, p.autostart, p.pnl_total, p.closed_trades)

    def list_pairs(self) -> list[PairDTO]:
        with SessionLocal() as s:
            return [self._pair_to_dto(p) for p in s.scalars(select(Pair).order_by(Pair.id)).all()]

    def get_pair(self, pair_id: int) -> PairDTO | None:
        with SessionLocal() as s:
            p = s.get(Pair, pair_id)
            return self._pair_to_dto(p) if p else None

    def add_pair(self, exchange: str, symbol: str) -> PairDTO:
        with SessionLocal() as s:
            p = Pair(exchange=exchange, symbol=symbol, status="STOPPED")
            s.add(p)
            s.commit()
            s.refresh(p)
            return self._pair_to_dto(p)

    def delete_pair(self, pair_id: int) -> None:
        with SessionLocal() as s:
            p = s.get(Pair, pair_id)
            if p:
                s.delete(p)
                s.commit()

    def set_pair_status(self, pair_id: int, status: str) -> PairDTO | None:
        if status not in PAIR_STATUSES:
            raise ValueError(f"Invalid status: {status}")
        with SessionLocal() as s:
            p = s.get(Pair, pair_id)
            if not p:
                return None
            p.status = status
            s.commit()
            s.refresh(p)
            return self._pair_to_dto(p)

    def stop_all_pairs(self) -> None:
        with SessionLocal() as s:
            for p in s.scalars(select(Pair)).all():
                p.status = "STOPPED"
            s.commit()

    def list_autostart_pairs(self) -> list[PairDTO]:
        with SessionLocal() as s:
            return [self._pair_to_dto(p) for p in s.scalars(select(Pair).where(Pair.autostart.is_(True))).all()]

    def get_pairs_by_status(self, statuses: list[str]) -> list[PairDTO]:
        with SessionLocal() as s:
            return [self._pair_to_dto(p) for p in s.scalars(select(Pair).where(Pair.status.in_(statuses))).all()]

    def mark_in_position(self, pair_id: int) -> None:
        self.set_pair_status(pair_id, "IN_POSITION")

    def mark_error(self, pair_id: int) -> None:
        self.set_pair_status(pair_id, "ERROR")

    def reset_pair_error(self, pair_id: int) -> bool:
        with SessionLocal() as s:
            p = s.get(Pair, pair_id)
            if not p or p.status != "ERROR":
                return False
            p.status = "STOPPED"
            s.commit()
            return True

    def set_pair_config(self, pair_id: int, config_json: str, autostart: bool) -> None:
        with SessionLocal() as s:
            p = s.get(Pair, pair_id)
            if p:
                p.config_json = config_json
                p.autostart = autostart
                s.commit()

    def get_pair_config_dict(self, pair_id: int) -> dict[str, Any] | None:
        with SessionLocal() as s:
            p = s.get(Pair, pair_id)
            if not p:
                return None
            try:
                return json.loads(p.config_json or "{}")
            except json.JSONDecodeError:
                return {}

    def get_global_defaults(self) -> dict[str, Any]:
        return {
            "max_concurrent_positions": self.get_setting_int("max_concurrent_positions", 2),
            "check_interval_sec": self.get_setting_int("check_interval_sec", 5),
            "trading_mode": self.get_setting("trading_mode") or "PAPER",
        }

    def get_setting(self, key: str) -> str | None:
        with SessionLocal() as s:
            obj = s.get(Setting, key)
            return obj.value if obj else None

    def set_setting(self, key: str, value: str) -> None:
        with SessionLocal() as s:
            obj = s.get(Setting, key)
            if not obj:
                obj = Setting(key=key, value=value)
                s.add(obj)
            else:
                obj.value = value
            s.commit()

    def get_setting_int(self, key: str, default: int) -> int:
        v = self.get_setting(key)
        try:
            return int(v) if v is not None else default
        except (TypeError, ValueError):
            return default

    def get_setting_float(self, key: str, default: float) -> float:
        v = self.get_setting(key)
        try:
            return float(v) if v is not None else default
        except (TypeError, ValueError):
            return default

    def get_setting_bool(self, key: str, default: bool) -> bool:
        v = self.get_setting(key)
        if v is None:
            return default
        return v.lower() in {"1", "true", "yes", "on"}

    def ensure_default_settings(self) -> None:
        defaults = {
            "max_concurrent_positions": "2",
            "check_interval_sec": "5",
            "trading_mode": "PAPER",
            "autostart_paper_enabled": "false",
            "autostart_live_enabled": "false",
        }
        for k, v in defaults.items():
            if self.get_setting(k) is None:
                self.set_setting(k, v)

    def save_api_credentials(self, exchange: str, api_key_enc: str, api_secret_enc: str, password_enc: str | None) -> None:
        with SessionLocal() as s:
            obj = s.get(ApiCredential, exchange)
            if not obj:
                obj = ApiCredential(exchange=exchange, api_key_enc=api_key_enc, api_secret_enc=api_secret_enc, password_enc=password_enc)
                s.add(obj)
            else:
                obj.api_key_enc = api_key_enc
                obj.api_secret_enc = api_secret_enc
                obj.password_enc = password_enc
            s.commit()

    def get_api_credentials(self, exchange: str) -> ApiCredentialDTO | None:
        with SessionLocal() as s:
            obj = s.get(ApiCredential, exchange)
            if not obj:
                return None
            return ApiCredentialDTO(obj.exchange, obj.api_key_enc, obj.api_secret_enc, obj.password_enc, obj.last_test_ok_at)

    def has_api_credentials(self, exchange: str) -> bool:
        return self.get_api_credentials(exchange) is not None

    def mark_api_test_success(self, exchange: str) -> None:
        with SessionLocal() as s:
            obj = s.get(ApiCredential, exchange)
            if obj:
                obj.last_test_ok_at = datetime.utcnow()
                s.commit()

    def api_test_recent_ok(self, exchange: str) -> bool:
        obj = self.get_api_credentials(exchange)
        return bool(obj and obj.last_test_ok_at and obj.last_test_ok_at > datetime.utcnow() - timedelta(days=1))

    def get_trade_stats(self, mode: str) -> dict[str, Any]:
        with SessionLocal() as s:
            q = s.scalars(select(Trade).where(Trade.mode == mode)).all()
            pnl = sum(t.pnl for t in q)
            wins = sum(1 for t in q if t.pnl > 0)
            return {"mode": mode, "trades": len(q), "wins": wins, "pnl_total": pnl}

    def get_daily_stats(self, mode: str) -> list[DailyStatDTO]:
        with SessionLocal() as s:
            rows = s.execute(
                select(func.date(Trade.closed_at), func.count(Trade.id), func.coalesce(func.sum(Trade.pnl), 0.0))
                .where(Trade.mode == mode)
                .group_by(func.date(Trade.closed_at))
                .order_by(func.date(Trade.closed_at))
            ).all()
            return [DailyStatDTO(str(d), int(c), float(p)) for d, c, p in rows]

    def record_trade_close(self, pair_id: int, mode: str, pnl: float) -> None:
        with SessionLocal() as s:
            t = Trade(pair_id=pair_id, mode=mode, pnl=pnl)
            s.add(t)
            p = s.get(Pair, pair_id)
            if p:
                p.closed_trades += 1
                p.pnl_total += pnl
                p.status = "STOPPED"
            s.commit()

    # compatibility wrappers
    def get_all_pairs(self) -> list[PairDTO]:
        return self.list_pairs()

    def update_pair_status(self, pair_id: int, status: str) -> PairDTO | None:
        return self.set_pair_status(pair_id, status)
