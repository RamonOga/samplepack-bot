"""/admin — один админ (settings.admin_id).

Каждый вход и каждое действие сверяется с ``message.from_user.id == admin_id``;
чужие сообщения молча игнорируются. Действия: добавить файл (архив ≤ лимита →
button_label → description_o2), список, скрыть/показать, удалить (запись + файл
с диска).
"""

from __future__ import annotations

import contextlib
import os
import sqlite3

from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from config import Config
from db import (
    add_file,
    delete_file,
    get_file_by_id,
    list_files,
    make_unique_slug,
    set_file_active,
)
from handlers.callbacks import AdminFileOp, AdminMenu
from states import AdminFlow

router = Router(name="admin")


def _is_admin(message: Message | CallbackQuery, admin_id: int) -> bool:
    user = getattr(message, "from_user", None)
    return user is not None and user.id == admin_id


def admin_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="➕ Добавить файл", callback_data=AdminMenu(action="add").pack()
                )
            ],
            [
                InlineKeyboardButton(
                    text="📄 Список файлов", callback_data=AdminMenu(action="list").pack()
                )
            ],
        ]
    )


def _format_list(db: sqlite3.Connection) -> str:
    rows = list_files(db)
    if not rows:
        return "Файлов пока нет."
    lines = []
    for row in rows:
        status = "активен" if row["active"] else "скрыт"
        lines.append(
            f"#{row['id']} «{row['button_label']}» [{row['slug']}] — {status},"
            f" {row['size_bytes']} байт"
        )
    return "\n".join(lines)


def _files_keyboard(db: sqlite3.Connection) -> InlineKeyboardMarkup:
    buttons = []
    for row in list_files(db):
        toggle_label = "👁 Скрыть" if row["active"] else "👁 Показать"
        buttons.append(
            [
                InlineKeyboardButton(
                    text=toggle_label,
                    callback_data=AdminFileOp(op="toggle", file_id=int(row["id"])).pack(),
                ),
                InlineKeyboardButton(
                    text="🗑 Удалить",
                    callback_data=AdminFileOp(op="delete", file_id=int(row["id"])).pack(),
                ),
            ]
        )
    buttons.append(
        [InlineKeyboardButton(text="◀️ Назад", callback_data=AdminMenu(action="menu").pack())]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("admin"))
async def cmd_admin(
    message: Message,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    if not _is_admin(message, config.admin_id):
        return
    await state.clear()
    await message.answer("Админ-панель:", reply_markup=admin_menu_keyboard())


@router.message(Command("cancel"))
async def cmd_cancel(
    message: Message,
    state: FSMContext,
    config: Config,
) -> None:
    if not _is_admin(message, config.admin_id):
        return
    await state.clear()
    await message.answer("Действие отменено.", reply_markup=admin_menu_keyboard())


@router.callback_query(AdminMenu.filter())
async def admin_menu_action(
    callback: CallbackQuery,
    callback_data: AdminMenu,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    if not _is_admin(callback, config.admin_id):
        await callback.answer()
        return

    action = callback_data.action
    if action == "add":
        await state.set_state(AdminFlow.AWAIT_ARCHIVE)
        limit_mb = config.max_archive_size_bytes // (1024 * 1024)
        await callback.message.edit_text(
            f"Пришли архив (zip/rar/...). Максимум {limit_mb} МБ.\n"
            "Отмена — /cancel."
        )
    elif action == "list":
        await state.clear()
        await callback.message.edit_text(
            _format_list(db), reply_markup=_files_keyboard(db)
        )
    elif action == "menu":
        await state.clear()
        await callback.message.edit_text("Админ-панель:", reply_markup=admin_menu_keyboard())
    await callback.answer()


@router.message(StateFilter(AdminFlow.AWAIT_ARCHIVE), F.document)
async def admin_archive(
    message: Message,
    state: FSMContext,
    bot: Bot,
    config: Config,
) -> None:
    if not _is_admin(message, config.admin_id):
        return
    doc = message.document
    if doc is None:
        return
    if doc.file_size is not None and doc.file_size > config.max_archive_size_bytes:
        limit_mb = config.max_archive_size_bytes // (1024 * 1024)
        await message.answer(
            f"Архив слишком большой (>{limit_mb} МБ). Пришли архив меньшего размера."
        )
        return

    filename = doc.file_name or f"file_{doc.file_id}"
    dest = os.path.join(config.files_dir, f"{doc.file_id}_{filename}")
    os.makedirs(config.files_dir, exist_ok=True)
    await bot.download(doc, destination=dest)

    await state.update_data(
        archive_path=dest,
        size_bytes=doc.file_size or 0,
    )
    await state.set_state(AdminFlow.AWAIT_LABEL)
    await message.answer("Теперь пришли название кнопки (button_label).")


@router.message(StateFilter(AdminFlow.AWAIT_LABEL), F.text)
async def admin_label(
    message: Message,
    state: FSMContext,
    config: Config,
) -> None:
    if not _is_admin(message, config.admin_id):
        return
    label = (message.text or "").strip()
    if not label:
        await message.answer("Название не может быть пустым.")
        return
    await state.update_data(button_label=label)
    await state.set_state(AdminFlow.AWAIT_DESCRIPTION)
    await message.answer("Теперь пришли описание архива (О2).")


@router.message(StateFilter(AdminFlow.AWAIT_DESCRIPTION), F.text)
async def admin_description(
    message: Message,
    state: FSMContext,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    if not _is_admin(message, config.admin_id):
        return
    description = (message.text or "").strip()
    data = await state.get_data()
    label = str(data.get("button_label", "")).strip()
    if not label:
        await state.clear()
        await message.answer("Что-то пошло не так. Начни заново через /admin.")
        return

    slug = make_unique_slug(db, label)
    file_id = add_file(
        db,
        slug=slug,
        button_label=label,
        description_o2=description,
        archive_path=str(data.get("archive_path", "")),
        size_bytes=int(data.get("size_bytes", 0)),
    )
    await state.clear()
    await message.answer(f"Файл добавлен: #{file_id} «{label}».")


@router.callback_query(AdminFileOp.filter())
async def admin_file_op(
    callback: CallbackQuery,
    callback_data: AdminFileOp,
    config: Config,
    db: sqlite3.Connection,
) -> None:
    if not _is_admin(callback, config.admin_id):
        await callback.answer()
        return

    row = get_file_by_id(db, callback_data.file_id)
    if row is None:
        await callback.answer("Файл не найден", show_alert=True)
        return

    if callback_data.op == "toggle":
        set_file_active(db, callback_data.file_id, not bool(row["active"]))
        await callback.answer("Статус обновлён")
    elif callback_data.op == "delete":
        archive_path = delete_file(db, callback_data.file_id)
        if archive_path and os.path.isfile(archive_path):
            with contextlib.suppress(OSError):
                os.remove(archive_path)
        await callback.answer("Файл удалён")

    await callback.message.edit_text(
        _format_list(db), reply_markup=_files_keyboard(db)
    )
