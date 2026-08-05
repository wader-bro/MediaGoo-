"""MediaGo — "aqlli" qabul: bo'lim tanlanmagan bo'lsa ham xabarni tushunadi.

  • havola      → yuklash tugmalari
  • video       → doira video / musiqa / audio tugmalari
  • ovoz, audio → qo'shiqni aniqlash
  • rasm        → skrinshotdan qo'shiq nomini o'qish

GURUHLARDA XULQ-ATVOR
─────────────────────
Guruh va kanallarda bot **faqat media havolasiga** javob beradi.
Har qanday video, ovoz yoki tanimagan xabarga javob berish guruhni
bezovta qiladi (va botni guruhdan chiqarib yuborishga olib keladi),
shuning uchun qolgan hollarda bot **jim turadi**.
Shaxsiy chatda esa hammasi avvalgidek ishlaydi.
"""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from config import INCOMING_LIMIT_BYTES, INCOMING_LIMIT_MB
from core import storage
from core.i18n import t
from keyboards import kb
from services import downloader, music

router = Router(name="smart")

# Faqat shaxsiy chat — guruhlarda bot o'z-o'zidan gapirmaydi
PRIVATE = F.chat.type == "private"


@router.message(F.text.func(lambda s: downloader.find_url(s) is not None))
async def any_link(message: Message, state: FSMContext, lang: str) -> None:
    from handlers.download import handle_link
    await handle_link(message, state, lang)


@router.message(F.caption.func(lambda s: downloader.find_url(s) is not None))
async def captioned_link(message: Message, state: FSMContext, lang: str) -> None:
    from handlers.download import handle_link
    await handle_link(message, state, lang)


@router.message(PRIVATE, F.video | F.animation)
async def any_video(message: Message, lang: str) -> None:
    file_obj = message.video or message.animation
    size = file_obj.file_size or 0
    if size > INCOMING_LIMIT_BYTES:
        await message.answer(
            t("in_too_big", lang, size=f"{size / 1024 / 1024:.1f}", limit=INCOMING_LIMIT_MB),
            reply_markup=kb.main_menu(lang),
        )
        return
    token = storage.put_token({"file_id": file_obj.file_id, "used": set()})
    await message.answer(t("smart_video", lang), reply_markup=kb.smart_video(lang, token))


@router.message(PRIVATE, F.voice | F.audio)
async def any_audio(message: Message, lang: str) -> None:
    from handlers.music import _recognize_flow

    if not music.shazam_available():
        await message.answer(t("mu_shazam_missing", lang), reply_markup=kb.music_menu(lang))
        return
    file_obj = message.voice or message.audio
    await _recognize_flow(
        message, file_obj.file_id, ".ogg" if message.voice else ".mp3", lang,
        file_size=file_obj.file_size or 0,
    )


@router.message(PRIVATE, F.video_note)
async def any_video_note(message: Message, lang: str) -> None:
    from handlers.music import _recognize_flow

    if not music.shazam_available():
        await message.answer(t("mu_intro", lang), reply_markup=kb.music_menu(lang))
        return
    await _recognize_flow(
        message, message.video_note.file_id, ".mp4", lang,
        file_size=message.video_note.file_size or 0,
    )


@router.message(PRIVATE, F.photo)
async def any_photo(message: Message, lang: str) -> None:
    from handlers.music import on_photo

    if not music.ocr_available():
        await message.answer(t("unknown", lang), reply_markup=kb.main_menu(lang))
        return

    class _NoState:  # OCR oqimi state'ni tozalashi uchun yengil zaxira
        async def clear(self) -> None:
            return None

    await on_photo(message, _NoState(), lang)  # type: ignore[arg-type]


@router.message(PRIVATE)
async def fallback(message: Message, lang: str) -> None:
    """Tanimagan xabar — faqat shaxsiy chatda javob beriladi.

    Guruhlarda bu handler umuman ishlamaydi: bot har bir begona xabarga
    «Tushunmadim» deb javob bersa, guruhni bezovta qilgan bo'lardi.
    """
    await message.answer(t("unknown", lang), reply_markup=kb.main_menu(lang))
