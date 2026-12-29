"""Middleware для проброса конфигурации и соединения с БД в хендлеры.

Хендлеры объявляют параметры ``config: Config`` и ``db: sqlite3.Connection``,
aiogram подставляет их по имени из ``data``, куда их кладёт этот middleware.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from config import Config


class DependenciesMiddleware(BaseMiddleware):
    def __init__(self, config: Config, conn: sqlite3.Connection) -> None:
        self.config = config
        self.conn = conn

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        data["config"] = self.config
        data["db"] = self.conn
        return await handler(event, data)
