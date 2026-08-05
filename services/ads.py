"""MediaGo — reklamalarni ko'rsatish xizmati.

Reklama **faqat** admin panelda yoqilgan bo'lsa ko'rsatiladi
(`ads_enabled` sozlamasi standart holatda o'chiq) — shuning uchun
botning mavjud ishlashi hech qanday o'zgarmaydi.
"""
from __future__ import annotations

import contextlib
import logging
import random
import re

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LinkPreviewOptions,
    Message,
)

from database import repo
from database.models import Ad, AdKind, AdMode

log = logging.getLogger("mediago.ads")

_URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
_SPLIT_RE = re.compile(r"\s+[-–—]\s+|\s*\|\s*")


_ANY_URL = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)


def find_url(text: str | None) -> str | None:
    """Matndagi birinchi havolani qaytaradi."""
    match = _ANY_URL.search(text or "")
    return match.group(0).rstrip(".,);") if match else None


def parse_buttons(raw: str) -> list[list[dict]]:
    """«Matn - https://havola» qatorlarini tugmalarga aylantiradi."""
    rows: list[list[dict]] = []
    for line in (raw or "").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = _SPLIT_RE.split(line, maxsplit=1)
        if len(parts) != 2:
            continue
        text, url = parts[0].strip(), parts[1].strip()
        if not text or not _URL_RE.match(url):
            continue
        rows.append([{"text": text[:64], "url": url}])
    return rows


def build_markup(ad: Ad) -> InlineKeyboardMarkup | None:
    rows: list[list[InlineKeyboardButton]] = []
    for row in (ad.buttons or []):
        built = [
            InlineKeyboardButton(text=b["text"], url=b["url"])
            for b in row
            if isinstance(b, dict) and b.get("text") and b.get("url")
        ]
        if built:
            rows.append(built)
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None


async def render_ad(message: Message, ad: Ad, *, count_view: bool = True) -> bool:
    """Reklamani foydalanuvchiga yuboradi. Xato bo'lsa — jim o'tadi."""
    markup = build_markup(ad)
    try:
        if ad.kind == AdKind.photo and ad.file_id:
            await message.answer_photo(ad.file_id, caption=ad.text or None, reply_markup=markup)
        elif ad.kind == AdKind.video and ad.file_id:
            await message.answer_video(ad.file_id, caption=ad.text or None, reply_markup=markup)
        elif ad.kind == AdKind.animation and ad.file_id:
            await message.answer_animation(ad.file_id, caption=ad.text or None, reply_markup=markup)
        elif ad.kind == AdKind.link:
            # URL reklamasi — Telegram sahifa ko'rinishini (preview) chiqarsin
            if not (ad.text or "").strip():
                return False
            await message.answer(
                ad.text,
                reply_markup=markup,
                link_preview_options=LinkPreviewOptions(is_disabled=False, prefer_large_media=True),
            )
        else:
            if not (ad.text or "").strip():
                return False
            await message.answer(ad.text, reply_markup=markup)
    except Exception as e:
        log.warning("Reklamani yuborib bo'lmadi (id=%s): %s", ad.id, e)
        return False

    if count_view:
        await repo.bump_ad_views(ad.id)
    return True


def _due(ad: Ad, counter: int) -> bool:
    """Shu reklama hozir ko'rsatilishi kerakmi?"""
    if ad.mode == AdMode.random:
        return random.randint(1, 100) <= max(1, min(100, ad.chance))
    step = max(1, ad.every_n)
    return counter > 0 and counter % step == 0


async def after_download(
    message: Message, user_id: int, kind: str = "", platform: str | None = None
) -> None:
    """Har bir muvaffaqiyatli yuklamadan keyin chaqiriladi.

    Yuklamani statistikaga yozadi va kerak bo'lsa reklama ko'rsatadi.
    Baza ishlamasa yoki reklama o'chiq bo'lsa — hech narsa qilmaydi.
    """
    if not repo.DB_READY:
        return
    counter = await repo.log_download(user_id, kind, platform)
    if counter is None:
        return
    with contextlib.suppress(Exception):
        await maybe_show(message, user_id, int(counter))


async def maybe_show(message: Message, user_id: int, counter: int) -> bool:
    """Yuklamadan keyin chaqiriladi. Kerak bo'lsa bitta reklama ko'rsatadi.

    `counter` — foydalanuvchining oxirgi reklamadan keyingi yuklamalar soni.
    """
    if not repo.DB_READY or not await repo.get_flag("ads_enabled"):
        return False

    items = [a for a in (await repo.ads(active_only=True) or [])]
    if not items:
        return False

    due = [a for a in items if _due(a, counter)]
    if not due:
        return False

    ad = random.choice(due)
    shown = await render_ad(message, ad)
    if shown:
        with contextlib.suppress(Exception):
            await repo.reset_ads_counter(user_id)
    return shown
