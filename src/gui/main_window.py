from __future__ import annotations

from PySide6.QtWidgets import QLabel, QMainWindow, QTabWidget, QVBoxLayout, QWidget

from src.engine.engine import TradingEngine
from src.gui.pairs_tab import PairsTab
from src.gui.simple_tabs import PlaceholderTab
from src.gui.stats_tab import StatsTab
from src.storage.repository import Repository


class MainWindow(QMainWindow):
    def __init__(self, repository: Repository, engine: TradingEngine):
        super().__init__()
        self.repository = repository
        self.engine = engine
        self.setWindowTitle("bot14-fu")

        self.mode_label = QLabel()
        self.set_mode_label((self.repository.get_setting("trading_mode") or "PAPER").upper())

        self.pairs_tab = PairsTab(repository, engine)
        self.stats_tab = StatsTab(repository)

        tabs = QTabWidget()
        tabs.addTab(PlaceholderTab("API credentials"), "API")
        tabs.addTab(self.pairs_tab, "Пары")
        tabs.addTab(PlaceholderTab("Strategy settings"), "Настройки стратегии")
        tabs.addTab(PlaceholderTab("Filters"), "Фильтры")
        tabs.addTab(self.stats_tab, "Статистика")
        tabs.addTab(PlaceholderTab("Logs"), "Логи")

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.addWidget(self.mode_label)
        layout.addWidget(tabs)
        self.setCentralWidget(root)

        engine.signals.pairs_updated.connect(self.pairs_tab.load_pairs)
        engine.signals.stats_updated.connect(self.stats_tab.refresh)
        engine.signals.mode_changed.connect(self.set_mode_label)

    def set_mode_label(self, mode: str) -> None:
        self.mode_label.setText(f"Trading mode: {mode}")
