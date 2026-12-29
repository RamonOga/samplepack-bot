"""Пользовательский поток: О2 + [Подписаться][Скачать][◀️ В меню] и гейт подписки."""

from __future__ import annotations

import sqlite3

from aiogram import Bot, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from config import Config
from db import get_file_by_slug, get_settings, log_download
from handlers.callbacks import BackToMenu, FileDownload, FileSelect
from handlers.menu import menu_keyboard
from services.subscription import is_subscribed
from states import UserFlow

router = Router(name="files")


def file_info_keyboard(channel_url: str, slug: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔔 Подписаться", url=channel_url)],
            [InlineKeyboardButton(text="⬇️ Скачать", callback_data=FileDownload(slug=slug).pack())],
            [InlineKeyboardButton(text="◀️ В меню", callback_data=BackToMenu().pack())],
        ]
    )


@router.callback_query(FileSelect.filter(), StateFilter(UserFlow.MENU))
async def show_file_info(
    callback: CallbackQuery,
    callback_data: FileSelect,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    row = get_file_by_slug(db, callback_data.slug)
    if row is None or not row["active"]:
        await callback.answer("Файл недоступен", show_alert=True)
        return
    await state.set_state(UserFlow.FILE_INFO)
    await state.update_data(slug=callback_data.slug)
    text = row["description_o2"] or row["button_label"]
    await callback.message.edit_text(
        text, reply_markup=file_info_keyboard(config.channel_url, callback_data.slug)
    )
    await callback.answer()


@router.callback_query(BackToMenu.filter(), StateFilter(UserFlow.FILE_INFO))
async def back_to_menu(
    callback: CallbackQuery,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    await state.set_state(UserFlow.MENU)
    settings = get_settings(db)
    o1 = settings["o1_text"] if settings else config.o1_text
    user = callback.from_user
    user_id = user.id if user else 0
    await callback.message.edit_text(
        o1, reply_markup=menu_keyboard(db, user_id, config.admin_id)
    )
    await callback.answer()


@router.callback_query(FileDownload.filter(), StateFilter(UserFlow.FILE_INFO))
async def download_file(
    callback: CallbackQuery,
    callback_data: FileDownload,
    bot: Bot,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    row = get_file_by_slug(db, callback_data.slug)
    if row is None or not row["active"]:
        await callback.answer("Файл недоступен", show_alert=True)
        return

    user = callback.from_user
    if user is None:
        await callback.answer()
        return

    subscribed = await is_subscribed(bot, user.id, config.channel_id)
    if not subscribed:
        settings = get_settings(db)
        url = settings["channel_url"] if settings else config.channel_url
        await callback.answer("Сначала подпишись на канал", show_alert=True)
        await callback.message.answer(
            "Скачивание доступно только подписчикам канала.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="🔔 Подписаться", url=url)]]
            ),
        )
        log_download(db, user.id, int(row["id"]), ok=False)
        return

    try:
        await bot.send_document(
            chat_id=callback.message.chat.id,
            document=FSInputFile(path=row["archive_path"]),
            caption=row["button_label"],
        )
    except Exception:  # файл могли удалить с диска и т.п.
        await callback.answer("Не удалось отправить файл", show_alert=True)
        log_download(db, user.id, int(row["id"]), ok=False)
        return

    log_download(db, user.id, int(row["id"]), ok=True)
    await callback.answer()
