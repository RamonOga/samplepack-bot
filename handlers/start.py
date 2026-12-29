"""Точка входа /start: показ меню (О1), китов и нижней reply-панели."""

from __future__ import annotations

import sqlite3

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from config import Config
from handlers.menu import show_menu

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    await show_menu(message, state, config, db)
