"""MediaGo — admin panel kirish nazorati."""
from __future__ import annotations

from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message, TelegramObject, User

from config import ADMIN_IDS


def is_admin(user: User | None) -> bool:
    return bool(user and user.id in ADMIN_IDS)


class IsAdmin(BaseFilter):
    """Faqat ADMIN_IDS dagi foydalanuvchilar uchun.

    Router darajasida qo'llanadi — admin bo'lmagan har qanday so'rov
    handler'ga umuman yetib bormaydi.
    """

    async def __call__(self, event: TelegramObject) -> bool:
        user: User | None = None
        if isinstance(event, Message):
            user = event.from_user
        elif isinstance(event, CallbackQuery):
            user = event.from_user
        return is_admin(user)


class AdminStates:
    """Admin panel FSM holatlari uchun umumiy prefiks (states.py da)."""
