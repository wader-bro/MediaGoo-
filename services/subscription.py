"""MediaGo — majburiy obuna tekshiruvi.

Standart holatda **o'chirilgan** (`force_sub_enabled = 0`), shuning uchun
bot avvalgidek ishlashda davom etadi. Admin panelda yoqilgandagina ishlaydi.
"""
from __future__ import annotations

import contextlib
import logging

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import ADMIN_IDS
from core.i18n import t
from database import repo
from database.models import Channel

log = logging.getLogger("mediago.sub")

JOINED = {"member", "administrator", "creator"}


async def required_channels() -> list[Channel]:
    if not repo.DB_READY or not await repo.get_flag("force_sub_enabled"):
        return []
    return list(await repo.channels(active_only=True) or [])


async def missing_channels(bot: Bot, user_id: int) -> list[Channel]:
    """Foydalanuvchi obuna bo'lmagan kanallar ro'yxati."""
    if user_id in ADMIN_IDS:
        return []

    channels = await required_channels()
    if not channels:
        return []

    missing: list[Channel] = []
    for channel in channels:
        try:
            member = await bot.get_chat_member(channel.chat_id, user_id)
            if member.status not in JOINED:
                missing.append(channel)
        except Exception as e:
            # Bot kanaldan chiqarilgan yoki kanal o'chirilgan bo'lsa —
            # foydalanuvchini bloklamaymiz, shunchaki o'tkazib yuboramiz.
            log.warning("Obunani tekshirib bo'lmadi (%s): %s", channel.chat_id, e)
            continue
    return missing


def keyboard(lang: str, channels: list[Channel]) -> InlineKeyboardMarkup:
    rows = []
    for channel in channels:
        link = channel.link
        if link:
            rows.append([InlineKeyboardButton(text=f"📢 {channel.label[:32]}", url=link)])
    rows.append([InlineKeyboardButton(text=t("sub_btn_check", lang), callback_data="sub:check")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def mark_subscribed(user_id: int, value: bool) -> None:
    with contextlib.suppress(Exception):
        async with repo.raw_session() as session:
            from database.models import User
            user = await session.get(User, user_id)
            if user is not None:
                user.is_subscribed = value
