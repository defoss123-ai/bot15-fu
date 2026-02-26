from __future__ import annotations

import json

from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.engine.engine import TradingEngine
from src.storage.repository import Repository


class PairsTab(QWidget):
    def __init__(self, repository: Repository, engine: TradingEngine):
        super().__init__()
        self.repository = repository
        self.engine = engine
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "Exchange", "Symbol", "Status", "Autostart", "PnL"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        layout = QVBoxLayout(self)
        layout.addWidget(self.table)

        row = QHBoxLayout()
        buttons = [
            ("Добавить", self.add_pair),
            ("Удалить", self.delete_pair),
            ("Старт", lambda: self.set_selected_status("RUNNING")),
            ("Стоп", lambda: self.set_selected_status("STOPPED")),
            ("Старт все", self.start_all),
            ("Стоп все", self.repository_stop_all),
            ("Закрыть позицию", self.close_position),
            ("Настройки пары", self.pair_settings),
            ("Сбросить ошибку", self.reset_error),
            ("Перезапуск движка", self.engine.restart),
        ]
        for title, cb in buttons:
            b = QPushButton(title)
            b.clicked.connect(cb)
            row.addWidget(b)
        layout.addLayout(row)
        self.load_pairs()

    def selected_pair_id(self) -> int | None:
        r = self.table.currentRow()
        if r < 0:
            return None
        return int(self.table.item(r, 0).text())

    def load_pairs(self) -> None:
        pairs = self.repository.list_pairs()
        self.table.setRowCount(len(pairs))
        for i, p in enumerate(pairs):
            self.table.setItem(i, 0, QTableWidgetItem(str(p.id)))
            self.table.setItem(i, 1, QTableWidgetItem(p.exchange))
            self.table.setItem(i, 2, QTableWidgetItem(p.symbol))
            self.table.setItem(i, 3, QTableWidgetItem(p.status))
            self.table.setItem(i, 4, QTableWidgetItem("yes" if p.autostart else "no"))
            self.table.setItem(i, 5, QTableWidgetItem(f"{p.pnl_total:.2f}"))

    def add_pair(self) -> None:
        exchange, ok1 = QInputDialog.getText(self, "Exchange", "Exchange:")
        symbol, ok2 = QInputDialog.getText(self, "Symbol", "Symbol:")
        if ok1 and ok2 and exchange and symbol:
            self.repository.add_pair(exchange, symbol)
            self.load_pairs()

    def delete_pair(self) -> None:
        pair_id = self.selected_pair_id()
        if pair_id is not None:
            self.repository.delete_pair(pair_id)
            self.load_pairs()

    def set_selected_status(self, status: str) -> None:
        pair_id = self.selected_pair_id()
        if pair_id is not None:
            self.repository.set_pair_status(pair_id, status)
            self.load_pairs()

    def start_all(self) -> None:
        for p in self.repository.list_pairs():
            self.repository.set_pair_status(p.id, "RUNNING")
        self.load_pairs()

    def repository_stop_all(self) -> None:
        self.repository.stop_all_pairs()
        self.load_pairs()

    def close_position(self) -> None:
        pair_id = self.selected_pair_id()
        if pair_id is not None:
            self.engine.close_position_cb(pair_id)
            self.load_pairs()

    def pair_settings(self) -> None:
        pair_id = self.selected_pair_id()
        if pair_id is None:
            return
        cfg = self.repository.get_pair_config_dict(pair_id) or {}
        text, ok = QInputDialog.getMultiLineText(self, "JSON config", "Config JSON:", json.dumps(cfg, indent=2))
        if ok:
            try:
                parsed = json.loads(text or "{}")
                self.repository.set_pair_config(pair_id, json.dumps(parsed), bool(parsed.get("autostart", False)))
            except json.JSONDecodeError:
                QMessageBox.warning(self, "Ошибка", "Невалидный JSON")
        self.load_pairs()

    def reset_error(self) -> None:
        pair_id = self.selected_pair_id()
        if pair_id is not None:
            self.repository.reset_pair_error(pair_id)
            self.load_pairs()
