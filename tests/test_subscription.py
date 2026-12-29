"""Тесты проверки подписки (getChatMember)."""

import pytest

from services.subscription import is_subscribed


class _Bot:
    def __init__(self, status=None, error=None):
        self._status = status
        self._error = error
        self.calls = []

    async def get_chat_member(self, chat_id, user_id):
        self.calls.append((chat_id, user_id))
        if self._error is not None:
            raise self._error
        return type("M", (), {"status": self._status})()


@pytest.mark.asyncio
async def test_member_is_subscribed():
    bot = _Bot(status="member")
    assert await is_subscribed(bot, 1, "-1001") is True
    assert bot.calls == [("-1001", 1)]


@pytest.mark.asyncio
async def test_admin_and_creator_are_subscribed():
    for status in ("administrator", "creator"):
        assert await is_subscribed(_Bot(status=status), 1, "-1001") is True


@pytest.mark.asyncio
async def test_left_is_not_subscribed():
    assert await is_subscribed(_Bot(status="left"), 1, "-1001") is False


@pytest.mark.asyncio
async def test_api_error_is_not_subscribed():
    assert await is_subscribed(_Bot(error=RuntimeError("boom")), 1, "-1001") is False
