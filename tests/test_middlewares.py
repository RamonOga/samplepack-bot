"""Тест middleware: проброс config и db в data хендлеров."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from middlewares import DependenciesMiddleware


@pytest.mark.asyncio
async def test_middleware_injects_config_and_db(config, conn):
    mw = DependenciesMiddleware(config, conn)
    captured: dict = {}

    async def handler(event, data):
        captured.update(data)
        return "ok"

    result = await mw(handler, event=SimpleNamespace(), data={})
    assert result == "ok"
    assert captured["config"] is config
    assert captured["db"] is conn
