from src.storage.repository import Repository


def test_default_settings_exist():
    repo = Repository()
    repo.ensure_default_settings()
    assert repo.get_setting("trading_mode") in {"PAPER", "LIVE"}
    assert repo.get_setting_int("max_concurrent_positions", 0) > 0
