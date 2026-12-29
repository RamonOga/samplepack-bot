"""Конфигурация бота из переменных окружения.

Все обязательные значения читаются из env; секреты никуда не пишутся и не
логируются. Лимит размера архива вынесен в env (по умолчанию ~20 МБ — лимит
getFile у Telegram Bot API).
"""

from __future__ import annotations

import os
from dataclasses import dataclass

# Лимит getFile для ботов: файлы до 20 МБ можно скачать напрямую.
DEFAULT_MAX_ARCHIVE_SIZE_BYTES = 20 * 1024 * 1024  # 20 МиБ

DEFAULT_O1_TEXT = (
    "Привет! Это бот-раздача сэмпл-паков.\n"
    "Выбери архив ниже и подпишись на канал, чтобы скачать."
)


@dataclass(frozen=True)
class Config:
    bot_token: str
    channel_id: str
    channel_url: str
    admin_id: int
    o1_text: str
    max_archive_size_bytes: int
    db_path: str
    files_dir: str

    @classmethod
    def from_env(cls, environ: dict | None = None) -> Config:
        env = environ if environ is not None else os.environ

        bot_token = _required(env, "BOT_TOKEN")
        channel_id = _required(env, "CHANNEL_ID")
        channel_url = _required(env, "CHANNEL_URL")
        admin_id = _required_int(env, "ADMIN_ID")

        o1_text = env.get("O1_TEXT", "").strip() or DEFAULT_O1_TEXT
        max_archive_size_bytes = _optional_int(
            env, "MAX_ARCHIVE_SIZE_BYTES", DEFAULT_MAX_ARCHIVE_SIZE_BYTES
        )

        data_dir = env.get("DATA_DIR", "data").strip() or "data"
        files_dir = env.get("FILES_DIR", "files").strip() or "files"
        db_path = env.get("DB_PATH", "").strip() or os.path.join(data_dir, "bot.db")

        return cls(
            bot_token=bot_token,
            channel_id=channel_id,
            channel_url=channel_url,
            admin_id=admin_id,
            o1_text=o1_text,
            max_archive_size_bytes=max_archive_size_bytes,
            db_path=db_path,
            files_dir=files_dir,
        )


def _required(env: dict, name: str) -> str:
    value = env.get(name, "").strip()
    if not value:
        raise ValueError(f"{name} is required")
    return value


def _required_int(env: dict, name: str) -> int:
    raw = _required(env, name)
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


def _optional_int(env: dict, name: str, default: int) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


def load_config() -> Config:
    """Загрузить конфигурацию из окружения процесса (как в проде, так и в docker)."""
    return Config.from_env()
