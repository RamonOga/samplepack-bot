"""Состояния FSM: пользовательский поток и /admin."""

from aiogram.fsm.state import State, StatesGroup


class UserFlow(StatesGroup):
    MENU = State()  # показано меню О1
    FILE_INFO = State()  # показано описание О2


class AdminFlow(StatesGroup):
    AWAIT_ARCHIVE = State()
    AWAIT_LABEL = State()
    AWAIT_DESCRIPTION = State()
