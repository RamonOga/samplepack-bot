"""Общие фикстуры: конфиг, in-memory БД, FSM-контекст."""

from __future__ import annotations

import pytest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.memory import MemoryStorage

from config import Config


@pytest.fixture
def config() -> Config:
    return Config(
        bot_token="test-token",
        channel_id="-1001234567890",
        channel_url="https://t.me/testchannel",
        admin_id=12345,
        o1_text="Привет! Выбери архив.",
        max_archive_size_bytes=20 * 1024 * 1024,
        db_path="data/bot.db",
        files_dir="/tmp/samplepack-files",
    )


@pytest.fixture
def conn():
    from db import connect, init_db

    c = connect(":memory:")
    init_db(c)
    yield c
    c.close()


@pytest.fixture
def fsm_context() -> FSMContext:
    storage = MemoryStorage()
    key = StorageKey(bot_id=1, chat_id=100, user_id=200)
    return FSMContext(storage=storage, key=key)
