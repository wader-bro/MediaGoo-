"""MediaGo — admin panel FSM holatlari."""
from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class ChannelForm(StatesGroup):
    waiting_channel = State()


class AdForm(StatesGroup):
    waiting_title = State()
    waiting_content = State()
    waiting_buttons = State()
    waiting_rule = State()
    editing_content = State()


class BroadcastForm(StatesGroup):
    waiting_message = State()
    confirming = State()


class UserForm(StatesGroup):
    waiting_ban = State()
    waiting_unban = State()
    waiting_lookup = State()


class RewardForm(StatesGroup):
    waiting_reward = State()


class AdminForm(StatesGroup):
    waiting_admin = State()
