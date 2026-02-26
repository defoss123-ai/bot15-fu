from __future__ import annotations

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from src.storage.repository import Repository


class StatsTab(QWidget):
    def __init__(self, repository: Repository):
        super().__init__()
        self.repository = repository
        self.summary = QLabel("-")
        self.daily = QLabel("-")
        layout = QVBoxLayout(self)
        layout.addWidget(self.summary)
        layout.addWidget(self.daily)
        self.refresh()

    def refresh(self) -> None:
        mode = (self.repository.get_setting("trading_mode") or "PAPER").upper()
        s = self.repository.get_trade_stats(mode)
        d = self.repository.get_daily_stats(mode)
        self.summary.setText(f"Mode={mode} Trades={s['trades']} Wins={s['wins']} PnL={s['pnl_total']:.2f}")
        self.daily.setText("Daily: " + ", ".join(f"{x.date}:{x.pnl:.2f}" for x in d[-5:]))
