"""Тесты конфигурации из env."""

import pytest

from config import DEFAULT_MAX_ARCHIVE_SIZE_BYTES, Config


def _env(**overrides) -> dict:
    base = {
        "BOT_TOKEN": "123:abc",
        "CHANNEL_ID": "-100111",
        "CHANNEL_URL": "https://t.me/ch",
        "ADMIN_ID": "42",
    }
    base.update(overrides)
    return base


def test_full_config():
    cfg = Config.from_env(_env())
    assert cfg.bot_token == "123:abc"
    assert cfg.channel_id == "-100111"
    assert cfg.channel_url == "https://t.me/ch"
    assert cfg.admin_id == 42
    assert cfg.max_archive_size_bytes == DEFAULT_MAX_ARCHIVE_SIZE_BYTES
    assert cfg.db_path == "data/bot.db"
    assert cfg.files_dir == "files"


def test_default_max_archive_size_is_20_mb():
    assert DEFAULT_MAX_ARCHIVE_SIZE_BYTES == 20 * 1024 * 1024


def test_max_archive_size_from_env():
    cfg = Config.from_env(_env(MAX_ARCHIVE_SIZE_BYTES="1048576"))
    assert cfg.max_archive_size_bytes == 1048576


@pytest.mark.parametrize("missing", ["BOT_TOKEN", "CHANNEL_ID", "CHANNEL_URL", "ADMIN_ID"])
def test_required_vars(missing):
    env = _env()
    del env[missing]
    with pytest.raises(ValueError, match=missing):
        Config.from_env(env)


def test_admin_id_must_be_int():
    with pytest.raises(ValueError, match="ADMIN_ID must be an integer"):
        Config.from_env(_env(ADMIN_ID="not-an-int"))


def test_custom_dirs_and_db_path():
    cfg = Config.from_env(_env(DATA_DIR="d", FILES_DIR="f", DB_PATH="d/x.db"))
    assert cfg.db_path == "d/x.db"
    assert cfg.files_dir == "f"
