"""Тесты хендлеров: моки Telegram-клиента (FakeBot) и БД (in-memory).

Хендлеры вызываются напрямую; aiogram-декораторы только регистрируют их в роутере,
сама функция остаётся вызываемой с явными аргументами.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import db as db_module
from handlers.admin import (
    admin_archive,
    admin_description,
    admin_file_op,
    admin_label,
    cmd_admin,
)
from handlers.callbacks import AdminFileOp, BackToMenu, FileDownload, FileSelect
from handlers.files import back_to_menu, download_file, file_info_keyboard, show_file_info
from handlers.menu import main_reply_keyboard, menu_keyboard, on_admin_button, on_menu_button
from handlers.start import cmd_start
from states import AdminFlow, UserFlow
from tests.fakes import FakeBot, FakeCallbackQuery, FakeMessage


def _seed(conn, slug="pack-1", label="Pack 1", description="Описание архива",
          archive_path="/tmp/pack.zip", active=True, size=100):
    fid = db_module.add_file(conn, slug, label, description, archive_path, size)
    if not active:
        db_module.set_file_active(conn, fid, False)
    return fid


@pytest.mark.asyncio
async def test_start_sets_menu_and_shows_o1(config, conn, fsm_context):
    db_module.ensure_settings(
        conn, "Привет!", config.channel_id, config.channel_url, config.admin_id
    )
    _seed(conn)
    msg = FakeMessage()
    await cmd_start(msg, state=fsm_context, config=config, db=conn)
    assert await fsm_context.get_state() == UserFlow.MENU.state
    assert msg.answers
    assert msg.answers[0][0] == "Привет!"


@pytest.mark.asyncio
async def test_show_file_info_moves_to_file_info(config, conn, fsm_context):
    _seed(conn, slug="pack-1", description="Описание архива")
    await fsm_context.set_state(UserFlow.MENU)
    cb = FakeCallbackQuery()
    await show_file_info(
        cb, FileSelect(slug="pack-1"), state=fsm_context, config=config, db=conn
    )
    assert await fsm_context.get_state() == UserFlow.FILE_INFO.state
    assert cb.message.edits and cb.message.edits[0][0] == "Описание архива"


def test_file_info_keyboard_has_back_button():
    kb = file_info_keyboard("https://t.me/testchannel", "pack-1")
    rows = kb.inline_keyboard
    assert len(rows) == 3
    assert rows[0][0].text == "🔔 Подписаться"
    assert rows[1][0].text == "⬇️ Скачать"
    assert rows[2][0].text == "◀️ В меню"
    assert rows[2][0].callback_data == BackToMenu().pack()


@pytest.mark.asyncio
async def test_back_to_menu_returns_to_menu(config, conn, fsm_context):
    db_module.ensure_settings(
        conn, "Привет!", config.channel_id, config.channel_url, config.admin_id
    )
    _seed(conn, slug="pack-1", label="Pack 1")
    await fsm_context.set_state(UserFlow.FILE_INFO)
    cb = FakeCallbackQuery()
    await back_to_menu(cb, state=fsm_context, config=config, db=conn)
    assert await fsm_context.get_state() == UserFlow.MENU.state
    assert cb.message.edits
    assert cb.message.edits[0][0] == "Привет!"
    kb = cb.message.edits[0][1]
    assert kb.inline_keyboard[0][0].text == "Pack 1"


@pytest.mark.asyncio
async def test_back_to_menu_falls_back_to_config_o1(config, conn, fsm_context):
    _seed(conn, slug="pack-1", label="Pack 1")
    await fsm_context.set_state(UserFlow.FILE_INFO)
    cb = FakeCallbackQuery()
    await back_to_menu(cb, state=fsm_context, config=config, db=conn)
    assert await fsm_context.get_state() == UserFlow.MENU.state
    assert cb.message.edits and cb.message.edits[0][0] == config.o1_text
    assert menu_keyboard(conn).inline_keyboard[0][0].text == "Pack 1"


@pytest.mark.asyncio
async def test_download_requires_subscription(config, conn):
    _seed(conn)
    bot = FakeBot(subscribed=False)
    cb = FakeCallbackQuery()
    await download_file(cb, FileDownload(slug="pack-1"), bot=bot, config=config, db=conn)
    assert bot.sent_documents == []
    assert db_module.count_downloads(conn) == 1
    row = conn.execute("SELECT ok FROM download_log").fetchone()
    assert row["ok"] == 0
    assert any(alert for (_, alert) in cb.answers if alert)


@pytest.mark.asyncio
async def test_download_hint_keyboard_has_subscribe_emoji(config, conn):
    _seed(conn, slug="pack-1")
    bot = FakeBot(subscribed=False)
    cb = FakeCallbackQuery()
    await download_file(cb, FileDownload(slug="pack-1"), bot=bot, config=config, db=conn)
    # Подсказка «Скачивание доступно только подписчикам канала» приходит в
    # cb.message.answers с reply_markup.
    hint_messages = [
        (text, markup)
        for (text, markup) in cb.message.answers
        if text == "Скачивание доступно только подписчикам канала."
    ]
    assert len(hint_messages) == 1
    _, markup = hint_messages[0]
    assert markup is not None
    assert markup.inline_keyboard[0][0].text == "🔔 Подписаться"


@pytest.mark.asyncio
async def test_download_subscribed_sends_document(config, conn):
    _seed(conn, slug="pack-1")
    bot = FakeBot(subscribed=True)
    cb = FakeCallbackQuery()
    await download_file(cb, FileDownload(slug="pack-1"), bot=bot, config=config, db=conn)
    assert len(bot.sent_documents) == 1
    chat_id, _document, caption = bot.sent_documents[0]
    assert chat_id == 100
    assert caption == "Pack 1"
    assert bot.chat_member_calls == [(config.channel_id, 200)]
    assert db_module.count_downloads(conn) == 1
    row = conn.execute("SELECT ok FROM download_log").fetchone()
    assert row["ok"] == 1


@pytest.mark.asyncio
async def test_download_missing_file(config, conn):
    bot = FakeBot(subscribed=True)
    cb = FakeCallbackQuery()
    await download_file(cb, FileDownload(slug="nope"), bot=bot, config=config, db=conn)
    assert bot.sent_documents == []
    assert db_module.count_downloads(conn) == 0


@pytest.mark.asyncio
async def test_admin_ignores_non_admin(config, conn, fsm_context):
    msg = FakeMessage(from_user_id=999)
    await cmd_admin(msg, state=fsm_context, config=config, db=conn)
    assert msg.answers == []


@pytest.mark.asyncio
async def test_admin_answers_to_admin(config, conn, fsm_context):
    msg = FakeMessage(from_user_id=config.admin_id)
    await cmd_admin(msg, state=fsm_context, config=config, db=conn)
    assert msg.answers and msg.answers[0][0] == "Админ-панель:"


@pytest.mark.asyncio
async def test_admin_add_flow_full(config, conn, fsm_context):
    bot = FakeBot()
    # 1) архив
    doc = SimpleNamespace(file_size=100, file_name="pack.zip", file_id="abc")
    msg_archive = FakeMessage(from_user_id=config.admin_id, document=doc)
    await admin_archive(msg_archive, state=fsm_context, bot=bot, config=config)
    assert await fsm_context.get_state() == AdminFlow.AWAIT_LABEL.state
    assert len(bot.downloads) == 1

    # 2) название
    msg_label = FakeMessage(text="Мой Пак", from_user_id=config.admin_id)
    await admin_label(msg_label, state=fsm_context, config=config)
    assert await fsm_context.get_state() == AdminFlow.AWAIT_DESCRIPTION.state

    # 3) описание
    msg_desc = FakeMessage(text="Крутой пак", from_user_id=config.admin_id)
    await admin_description(msg_desc, state=fsm_context, config=config, db=conn)
    assert await fsm_context.get_state() is None

    row = db_module.get_file_by_slug(conn, "moy-pak")
    assert row is not None
    assert row["description_o2"] == "Крутой пак"
    assert row["button_label"] == "Мой Пак"


@pytest.mark.asyncio
async def test_admin_rejects_oversized_archive(config, conn, fsm_context):
    bot = FakeBot()
    await fsm_context.set_state(AdminFlow.AWAIT_ARCHIVE)
    big = SimpleNamespace(
        file_size=config.max_archive_size_bytes + 1, file_name="big.zip", file_id="b"
    )
    msg = FakeMessage(from_user_id=config.admin_id, document=big)
    await admin_archive(msg, state=fsm_context, bot=bot, config=config)
    assert bot.downloads == []
    assert await fsm_context.get_state() == AdminFlow.AWAIT_ARCHIVE.state
    assert any("слишком большой" in (t or "") for t, _ in msg.answers)


@pytest.mark.asyncio
async def test_admin_hide_file(config, conn):
    fid = _seed(conn)
    cb = FakeCallbackQuery(from_user_id=config.admin_id)
    await admin_file_op(cb, AdminFileOp(op="toggle", file_id=fid), config=config, db=conn)
    assert db_module.get_file_by_id(conn, fid)["active"] == 0
    assert db_module.list_active_files(conn) == []


def test_main_reply_keyboard_admin_sees_both_buttons(config):
    kb = main_reply_keyboard(config, config.admin_id)
    assert kb.resize_keyboard is True
    texts = [btn.text for btn in kb.keyboard[0]]
    assert texts == ["🏠 Меню", "⚙️ Админ"]


def test_main_reply_keyboard_non_admin_sees_only_menu(config):
    kb = main_reply_keyboard(config, 999)
    assert kb.resize_keyboard is True
    texts = [btn.text for btn in kb.keyboard[0]]
    assert texts == ["🏠 Меню"]


@pytest.mark.asyncio
async def test_menu_button_shows_menu_and_resets_state(config, conn, fsm_context):
    db_module.ensure_settings(
        conn, "Привет!", config.channel_id, config.channel_url, config.admin_id
    )
    _seed(conn, slug="pack-1", label="Pack 1")
    await fsm_context.set_state(AdminFlow.AWAIT_LABEL)
    msg = FakeMessage(text="🏠 Меню", from_user_id=config.admin_id)
    await on_menu_button(msg, state=fsm_context, config=config, db=conn)
    assert await fsm_context.get_state() == UserFlow.MENU.state
    # О1 + инлайн-кнопки китов.
    assert msg.answers[0][0] == "Привет!"
    assert msg.answers[0][1].inline_keyboard[0][0].text == "Pack 1"
    # Reply-панель — отдельным сообщением.
    assert msg.answers[1][0] == "Навигация"
    reply_kb = msg.answers[1][1]
    assert reply_kb.keyboard[0][0].text == "🏠 Меню"
    assert reply_kb.keyboard[0][1].text == "⚙️ Админ"


@pytest.mark.asyncio
async def test_admin_button_shows_admin_panel(config, fsm_context):
    await fsm_context.set_state(AdminFlow.AWAIT_LABEL)
    msg = FakeMessage(text="⚙️ Админ", from_user_id=config.admin_id)
    await on_admin_button(msg, state=fsm_context, config=config)
    assert await fsm_context.get_state() is None
    assert msg.answers and msg.answers[0][0] == "Админ-панель:"


@pytest.mark.asyncio
async def test_admin_button_ignores_non_admin(config, fsm_context):
    await fsm_context.set_state(AdminFlow.AWAIT_LABEL)
    msg = FakeMessage(text="⚙️ Админ", from_user_id=999)
    await on_admin_button(msg, state=fsm_context, config=config)
    assert msg.answers == []
    assert await fsm_context.get_state() == AdminFlow.AWAIT_LABEL.state

