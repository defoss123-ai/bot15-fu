from __future__ import annotations

import random
import threading
import time

from PySide6.QtCore import QObject, Signal

from src.storage.repository import Repository


class EngineSignals(QObject):
    pairs_updated = Signal()
    stats_updated = Signal()
    mode_changed = Signal(str)
    log = Signal(str)


class TradingEngine:
    def __init__(self, repository: Repository):
        self.repository = repository
        self.signals = EngineSignals()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._autostart_for_mode()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def restart(self) -> None:
        self.stop()
        if self._thread:
            self._thread.join(timeout=2)
        self.start()

    def _autostart_for_mode(self) -> None:
        mode = (self.repository.get_setting("trading_mode") or "PAPER").upper()
        key = "autostart_live_enabled" if mode == "LIVE" else "autostart_paper_enabled"
        if self.repository.get_setting_bool(key, False):
            for pair in self.repository.list_autostart_pairs():
                self.repository.set_pair_status(pair.id, "RUNNING")
        self.signals.mode_changed.emit(mode)
        self.signals.pairs_updated.emit()

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self._tick()
            except Exception as exc:  # noqa: BLE001
                self.signals.log.emit(f"Engine error: {exc}")
            time.sleep(self.repository.get_setting_int("check_interval_sec", 5))

    def _tick(self) -> None:
        mode = (self.repository.get_setting("trading_mode") or "PAPER").upper()
        max_pos = self.repository.get_setting_int("max_concurrent_positions", 2)
        pairs = self.repository.get_pairs_by_status(["RUNNING", "WAITING_SLOT", "IN_POSITION"])
        in_position_count = sum(1 for p in pairs if p.status == "IN_POSITION")

        for pair in pairs:
            if pair.status == "RUNNING":
                if in_position_count >= max_pos:
                    self.repository.set_pair_status(pair.id, "WAITING_SLOT")
                    continue
                self.repository.mark_in_position(pair.id)
                in_position_count += 1
                self.signals.log.emit(f"Opened {mode} position for {pair.symbol}")
            elif pair.status == "WAITING_SLOT" and in_position_count < max_pos:
                self.repository.mark_in_position(pair.id)
                in_position_count += 1

        for pair in self.repository.get_pairs_by_status(["IN_POSITION"]):
            if random.random() < 0.2:
                self.close_position_cb(pair.id)

        self.signals.pairs_updated.emit()
        self.signals.stats_updated.emit()

    def close_position_cb(self, pair_id: int) -> None:
        mode = (self.repository.get_setting("trading_mode") or "PAPER").upper()
        pnl = round(random.uniform(-5.0, 10.0), 2)
        self.repository.record_trade_close(pair_id=pair_id, mode=mode, pnl=pnl)
        self.signals.log.emit(f"Closed {mode} position for pair_id={pair_id}, pnl={pnl}")
