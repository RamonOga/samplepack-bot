"""Фейки (моки) Telegram-объектов для тестов хендлеров."""

from __future__ import annotations

from types import SimpleNamespace


class FakeBot:
    """Мок aiogram.Bot: только методы, которые реально вызывают хендлеры."""

    def __init__(self, subscribed: bool = True, send_document_error: Exception | None = None):
        self.subscribed = subscribed
        self.send_document_error = send_document_error
        self.chat_member_calls: list[tuple] = []
        self.sent_documents: list[tuple] = []
        self.downloads: list[tuple] = []

    async def get_chat_member(self, chat_id, user_id):
        self.chat_member_calls.append((chat_id, user_id))
        status = "member" if self.subscribed else "left"
        return SimpleNamespace(status=status)

    async def send_document(self, chat_id, document, caption=None):
        if self.send_document_error is not None:
            raise self.send_document_error
        self.sent_documents.append((chat_id, document, caption))
        return SimpleNamespace(message_id=1)

    async def download(self, file, destination=None):
        self.downloads.append((file, destination))
        return None


class FakeMessage:
    def __init__(self, text: str = "", from_user_id: int = 200, chat_id: int = 100,
                 document: SimpleNamespace | None = None):
        self.text = text
        self.from_user = SimpleNamespace(id=from_user_id)
        self.chat = SimpleNamespace(id=chat_id)
        self.document = document
        self.answers: list[tuple] = []
        self.edits: list[tuple] = []

    async def answer(self, text=None, reply_markup=None):
        self.answers.append((text, reply_markup))
        return SimpleNamespace(message_id=1)

    async def edit_text(self, text=None, reply_markup=None):
        self.edits.append((text, reply_markup))
        return SimpleNamespace(message_id=1)


class FakeCallbackQuery:
    def __init__(self, from_user_id: int = 200, message: FakeMessage | None = None):
        self.from_user = SimpleNamespace(id=from_user_id)
        self.message = message or FakeMessage()
        self.answers: list[tuple] = []

    async def answer(self, text=None, show_alert=False):
        self.answers.append((text, show_alert))
        return True
