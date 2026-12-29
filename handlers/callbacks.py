"""CallbackData-фабрики для инлайн-кнопок."""

from aiogram.filters.callback_data import CallbackData


class FileSelect(CallbackData, prefix="file"):
    slug: str


class FileDownload(CallbackData, prefix="dl"):
    slug: str


class BackToMenu(CallbackData, prefix="back"):
    pass


class InfoButton(CallbackData, prefix="info"):
    pass


class AdminOpen(CallbackData, prefix="admopen"):
    pass


class AdminMenu(CallbackData, prefix="adm"):
    action: str  # "add" | "list" | "menu" | "cancel"


class AdminFileOp(CallbackData, prefix="admfile"):
    op: str  # "toggle" | "delete"
    file_id: int
