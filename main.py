"""Точка входа samplepack-bot.

Запускает aiogram 3 на long polling (без webhook и входящих портов), инициализирует
SQLite и регистрирует хендлеры.
"""

from __future__ import annotations

import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import load_config
from db import connect, ensure_settings, init_db
from handlers import admin, files, menu, start
from middlewares import DependenciesMiddleware

logger = logging.getLogger("samplepack-bot")


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    config = load_config()

    # data/ (SQLite) и files/ (архивы) — создаём при необходимости.
    data_dir = os.path.dirname(config.db_path) or "."
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(config.files_dir, exist_ok=True)

    conn = connect(config.db_path)
    init_db(conn)
    ensure_settings(
        conn, config.o1_text, config.channel_id, config.channel_url, config.admin_id
    )

    bot = Bot(token=config.bot_token)
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.middleware(DependenciesMiddleware(config, conn))
    dp.include_router(menu.router)
    dp.include_router(start.router)
    dp.include_router(files.router)
    dp.include_router(admin.router)

    logger.info("Starting long polling...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Stopped")
