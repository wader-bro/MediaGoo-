"""MediaGo — 3-bo'lim: istalgan videoni Telegram doira videosiga (video note) aylantirish."""
from __future__ import annotations

import asyncio
import contextlib
import html
from pathlib import Path

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from config import (
    CIRCLE_MAX_SEC,
    CIRCLE_SIZE,
    EFFECTS,
    INCOMING_LIMIT_BYTES,
    INCOMING_LIMIT_MB,
    MAX_FILE_BYTES,
    MAX_FILE_MB,
)
from core import storage
from core.animations import Loader, typing
from core.files import save_tg_file
from core.i18n import t
from core.states import Circle
from core.ui import edit_or_send, refresh_markup
from keyboards import kb
from services import ads, downloader, videotools

router = Router(name="circle")

_GATE = asyncio.Semaphore(2)


# ──────────────────────────── bo'lim ────────────────────────────────

async def open_section(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(Circle.waiting_video)
    await message.answer(t("ci_intro", lang), reply_markup=kb.cancel_home(lang))


@router.callback_query(F.data == "nav:ci")
async def cb_open(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await callback.answer()
    await state.set_state(Circle.waiting_video)
    await edit_or_send(callback, t("ci_intro", lang), kb.cancel_home(lang))


# ──────────────────────── video qabul qilish ────────────────────────

@router.message(Circle.waiting_video, F.video | F.animation | F.video_note | F.document)
async def on_video(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await offer_styles(message, lang)


@router.message(Circle.waiting_video, F.text)
async def on_link(message: Message, state: FSMContext, lang: str) -> None:
    """Havola yuborilsa — avval yuklab olamiz, keyin doira qilamiz."""
    url = downloader.find_url(message.text)
    if not url:
        await message.answer(t("ci_not_video", lang), reply_markup=kb.cancel_home(lang))
        return
    await state.clear()

    loader = Loader(message, t("dl_downloading", lang), frames="circle", interval=0.45)
    await loader.start()
    src: Path | None = None
    try:
        src = await downloader.download_video(url, max_height=720)
    except Exception as e:
        await loader.stop()
        await message.answer(t("dl_error", lang, err=html.escape(str(e)[:180])))
        return
    finally:
        with contextlib.suppress(Exception):
            await loader.stop()

    # yuklangan faylni Telegram'ga yuklab, file_id olamiz — keyin uslublarni almashtirish tez bo'ladi
    await _convert_and_send(message, src, "crop", lang, cleanup_src=True)
    token = storage.put_token({"url": url, "used": {"crop"}})
    await message.answer(t("ci_style", lang), reply_markup=kb.circle_styles(lang, token, {"crop"}))


async def offer_styles(message: Message, lang: str) -> Message | None:
    """Video qabul qilingach uslub tugmalarini ko'rsatadi."""
    file_obj = message.video or message.animation or message.video_note or message.document
    if file_obj is None:
        await message.answer(t("ci_not_video", lang))
        return None

    mime = getattr(file_obj, "mime_type", "") or ""
    if message.document and not mime.startswith("video"):
        await message.answer(t("ci_not_video", lang), reply_markup=kb.cancel_home(lang))
        return None

    # MUHIM: bot foydalanuvchidan fayl olishda Telegram chegarasi 20 MB
    # (lokal Bot API server bilan bu cheklov yo'q).
    size = getattr(file_obj, "file_size", 0) or 0
    if size > INCOMING_LIMIT_BYTES:
        await message.answer(
            t("in_too_big", lang, size=f"{size / 1024 / 1024:.1f}", limit=INCOMING_LIMIT_MB),
            reply_markup=kb.back_home(lang),
        )
        return None

    token = storage.put_token({"file_id": file_obj.file_id, "used": set()})
    return await message.answer(t("ci_style", lang), reply_markup=kb.circle_styles(lang, token))


# ──────────────────────────── konvertatsiya ─────────────────────────

@router.callback_query(F.data.startswith("ci:"))
async def cb_style(callback: CallbackQuery, lang: str) -> None:
    try:
        _, token, style = callback.data.split(":", 2)
    except ValueError:
        await callback.answer()
        return

    data = storage.get_token(token)
    if not data:
        await callback.answer(t("dl_expired", lang), show_alert=True)
        return

    await callback.answer()
    message = callback.message
    if message is None:
        return

    async with _GATE:
        src: Path | None = None
        try:
            if data.get("file_id"):
                src = await save_tg_file(message.bot, data["file_id"], ".mp4")
            else:
                loader = Loader(message, t("dl_downloading", lang), frames="download", interval=0.5)
                await loader.start()
                try:
                    src = await downloader.download_video(data["url"], max_height=720)
                finally:
                    await loader.stop()
            await _convert_and_send(message, src, style, lang, cleanup_src=True)
        except Exception as e:
            await message.answer(t("ci_error", lang, err=html.escape(str(e)[:180])))
            downloader.cleanup(src)
            return

    used = set(data.get("used") or set())
    used.add(style)
    storage.update_token(token, used=used)
    await refresh_markup(callback, kb.circle_styles(lang, token, used))
    await storage.a(storage.bump, "circles")
    await ads.after_download(message, callback.from_user.id, "circle")


async def _convert_and_send(
    message: Message, src: Path, style: str, lang: str, *, cleanup_src: bool = False
) -> None:
    loader = Loader(message, t("ci_processing", lang), frames="circle", interval=0.35)
    await loader.start()
    note: Path | None = None
    try:
        meta = await videotools.probe(src)
        if not meta.get("has_video"):
            await loader.stop()
            await message.answer(t("ci_not_video", lang))
            return

        note = await videotools.to_video_note(src, style, max_sec=CIRCLE_MAX_SEC)
        size = note.stat().st_size
        if size > MAX_FILE_BYTES:
            await loader.stop()
            await message.answer(t("dl_too_big", lang, size=f"{size / 1024 / 1024:.1f}", limit=MAX_FILE_MB))
            return

        await typing(message.bot, message.chat.id, ChatAction.UPLOAD_VIDEO_NOTE)
        note_meta = await videotools.probe(note)
        thumb = await videotools.make_thumbnail(note, at=0.5)
        await message.answer_video_note(
            video_note=FSInputFile(note),
            duration=int(note_meta.get("duration") or 0),
            length=CIRCLE_SIZE,
            thumbnail=FSInputFile(thumb) if thumb else None,
            message_effect_id=EFFECTS["like"] if message.chat.type == "private" else None,
        )
    finally:
        await loader.stop()
        downloader.cleanup(note)
        if cleanup_src:
            downloader.cleanup(src)

    await message.answer(t("ci_done", lang))
