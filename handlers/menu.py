"""Меню: инлайн-кнопки китов + «ℹ️ Информация»/«⚙️ Админ» и показ меню О1.

Всё меню — одна инлайн-клавиатура в одном сообщении: киты (по ряду на кнопку),
затем «ℹ️ Информация» всегда и «⚙️ Админ» только админу. Нижней reply-панели
нет. Кнопки «ℹ️ Информация» и «⚙️ Админ» срабатывают из любого состояния.
"""

from __future__ import annotations

import sqlite3

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from config import Config
from db import get_settings, list_active_files
from handlers.admin import admin_menu_keyboard
from handlers.callbacks import AdminOpen, FileSelect, InfoButton
from states import UserFlow

router = Router(name="menu")


def menu_keyboard(
    db: sqlite3.Connection, user_id: int, admin_id: int
) -> InlineKeyboardMarkup:
    """Инлайн-меню: киты + «ℹ️ Информация» всегда, «⚙️ Админ» — только админу."""
    buttons = [
        [
            InlineKeyboardButton(
                text=row["button_label"],
                callback_data=FileSelect(slug=row["slug"]).pack(),
            )
        ]
        for row in list_active_files(db)
    ]
    buttons.append(
        [InlineKeyboardButton(text="ℹ️ Информация", callback_data=InfoButton().pack())]
    )
    if user_id == admin_id:
        buttons.append(
            [InlineKeyboardButton(text="⚙️ Админ", callback_data=AdminOpen().pack())]
        )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def show_menu(
    message: Message,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    """Показать меню (О1 + инлайн-кнопки) одним сообщением."""
    await state.set_state(UserFlow.MENU)
    settings = get_settings(db)
    o1 = settings["o1_text"] if settings else config.o1_text
    user_id = message.from_user.id if message.from_user else 0
    await message.answer(o1, reply_markup=menu_keyboard(db, user_id, config.admin_id))


@router.callback_query(InfoButton.filter())
async def on_info_button(
    callback: CallbackQuery,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    """«ℹ️ Информация» — то же, что /start: вернуть меню (О1 + киты + кнопки)."""
    await state.set_state(UserFlow.MENU)
    settings = get_settings(db)
    o1 = settings["o1_text"] if settings else config.o1_text
    user = callback.from_user
    user_id = user.id if user else 0
    await callback.message.edit_text(
        o1, reply_markup=menu_keyboard(db, user_id, config.admin_id)
    )
    await callback.answer()


@router.callback_query(AdminOpen.filter())
async def on_admin_open(callback: CallbackQuery, state: FSMContext, config: Config) -> None:
    """«⚙️ Админ» — только админу: сбросить FSM и открыть админ-панель."""
    user = callback.from_user
    if user is None or user.id != config.admin_id:
        await callback.answer()
        return
    await state.clear()
    await callback.message.edit_text("Админ-панель:", reply_markup=admin_menu_keyboard())
    await callback.answer()
