"""MediaGo — UI yordamchilari (xabarni xavfsiz tahrirlash, media yuborish)."""
from __future__ import annotations

import contextlib
from pathlib import Path

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardMarkup, Message

# Bir marta yuklangan asset'larning file_id si (tezlik uchun)
_FILE_IDS: dict[str, str] = {}


async def edit_or_send(
    event: CallbackQuery | Message,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> Message | None:
    """Callback bo'lsa xabarni tahrirlaydi; imkonsiz bo'lsa yangisini yuboradi."""
    if isinstance(event, CallbackQuery):
        msg = event.message
        if msg is None:
            return None
        if msg.text is not None:
            try:
                return await msg.edit_text(text, reply_markup=reply_markup)
            except TelegramBadRequest as e:
                if "message is not modified" in str(e).lower():
                    return msg
        elif msg.caption is not None:
            with contextlib.suppress(TelegramBadRequest):
                return await msg.edit_caption(caption=text, reply_markup=reply_markup)
        return await msg.answer(text, reply_markup=reply_markup)
    return await event.answer(text, reply_markup=reply_markup)


async def refresh_markup(callback: CallbackQuery, markup: InlineKeyboardMarkup) -> None:
    """Faqat tugmalarni yangilaydi (masalan ✅ belgisini qo'yish uchun)."""
    with contextlib.suppress(TelegramBadRequest, Exception):
        await callback.message.edit_reply_markup(reply_markup=markup)


def cached_file(path: Path) -> str | FSInputFile:
    """Asset uchun saqlangan file_id bo'lsa uni, bo'lmasa faylni qaytaradi."""
    key = str(path)
    return _FILE_IDS.get(key) or FSInputFile(path)


def remember_file(path: Path, message: Message) -> None:
    """Yuborilgan asset'ning file_id sini eslab qoladi."""
    key = str(path)
    if key in _FILE_IDS:
        return
    file_id = None
    if message.animation:
        file_id = message.animation.file_id
    elif message.photo:
        file_id = message.photo[-1].file_id
    elif message.video:
        file_id = message.video.file_id
    elif message.document:
        file_id = message.document.file_id
    if file_id:
        _FILE_IDS[key] = file_id


def human_size(num: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024 or unit == "GB":
            return f"{num:.1f} {unit}" if unit != "B" else f"{num} B"
        num /= 1024.0
    return f"{num:.1f} GB"
