"""Точка входа /start: показ меню (О1) и кнопок активных файлов."""

from __future__ import annotations

import sqlite3

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import Config
from db import get_settings, list_active_files
from handlers.callbacks import FileSelect
from states import UserFlow

router = Router(name="start")


def menu_keyboard(db: sqlite3.Connection) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(
                text=row["button_label"],
                callback_data=FileSelect(slug=row["slug"]).pack(),
            )
        ]
        for row in list_active_files(db)
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    await state.set_state(UserFlow.MENU)
    settings = get_settings(db)
    o1 = settings["o1_text"] if settings else config.o1_text
    await message.answer(o1, reply_markup=menu_keyboard(db))
