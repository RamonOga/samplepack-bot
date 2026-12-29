"""Проверка подписки через Telegram Bot API (getChatMember)."""

from __future__ import annotations

from aiogram import Bot

# Статусы, при которых пользователь считается подписанным на канал.
SUBSCRIBED_STATUSES = frozenset({"creator", "administrator", "member"})


async def is_subscribed(bot: Bot, user_id: int, channel_id: str) -> bool:
    """Вернуть True, если пользователь — участник/админ канала.

    Гейт строго по getChatMember в момент нажатия «Скачать» (см. PLAN.md).
    Любая ошибка API трактуется как «не подписан».
    """
    try:
        member = await bot.get_chat_member(chat_id=channel_id, user_id=user_id)
    except Exception:  # Telegram API может вернуть что угодно
        return False
    return getattr(member, "status", None) in SUBSCRIBED_STATUSES
