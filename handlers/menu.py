"""Меню: инлайн-кнопки китов, нижняя reply-панель и показ меню О1.

Нижняя reply-панель («🏠 Меню» / «⚙️ Админ») ставится отдельным сообщением:
в одном сообщении нельзя совместить inline- и reply-клавиатуру (ограничение
Telegram). Роутер подключается раньше admin-роутера, поэтому текстовые кнопки
срабатывают из любого состояния, в т.ч. в середине админ-флоу добавления файла.
"""

from __future__ import annotations

import sqlite3

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

from config import Config
from db import get_settings, list_active_files
from handlers.admin import admin_menu_keyboard
from handlers.callbacks import FileSelect
from states import UserFlow

router = Router(name="reply_menu")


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


def main_reply_keyboard(config: Config, user_id: int) -> ReplyKeyboardMarkup:
    """Нижняя reply-панель: «🏠 Меню» всегда, «⚙️ Админ» — только админу."""
    buttons = [KeyboardButton(text="🏠 Меню")]
    if user_id == config.admin_id:
        buttons.append(KeyboardButton(text="⚙️ Админ"))
    return ReplyKeyboardMarkup(keyboard=[buttons], resize_keyboard=True)


async def show_menu(
    message: Message,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    """Показать меню (О1 + киты) и отдельным сообщением поставить reply-панель."""
    await state.set_state(UserFlow.MENU)
    settings = get_settings(db)
    o1 = settings["o1_text"] if settings else config.o1_text
    user_id = message.from_user.id if message.from_user else 0
    await message.answer(o1, reply_markup=menu_keyboard(db))
    await message.answer("Навигация", reply_markup=main_reply_keyboard(config, user_id))


@router.message(F.text == "🏠 Меню")
async def on_menu_button(
    message: Message,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    await show_menu(message, state, config, db)


@router.message(F.text == "⚙️ Админ")
async def on_admin_button(message: Message, state: FSMContext, config: Config) -> None:
    user = message.from_user
    if user is None or user.id != config.admin_id:
        return
    await state.clear()
    await message.answer("Админ-панель:", reply_markup=admin_menu_keyboard())
