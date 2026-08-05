"""MediaGo — FSM holatlari."""
from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class Download(StatesGroup):
    waiting_link = State()


class Music(StatesGroup):
    waiting_text = State()
    waiting_voice = State()
    waiting_video = State()
    waiting_photo = State()


class Circle(StatesGroup):
    waiting_video = State()


class Nick(StatesGroup):
    waiting_name = State()
