"""MediaGo — media playlist («Media yuklash» bo'limining playlisti).

Havoladan yuklangan har bir media «Playlistga o'tkazilsinmi?» tugmasi
orqali shu yerga tushadi. Ro'yxatdagi yozuvni bosish havolani qaytadan
tayyorlaydi — foydalanuvchi yana video/audio/rasm tanlashi mumkin.
"""
from __future__ import annotations

import contextlib
import html

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from core import storage
from core.animations import Loader
from core.i18n import t
from core.selection import Selection
from core.ui import edit_or_send
from keyboards import kb
from services import downloader

router = Router(name="media_playlist")

# Belgilab o'chirish uchun tanlangan medialar (foydalanuvchi bo'yicha)
picked = Selection()


def _text(items: list[dict], page: int, lang: str) -> str:
    pages = max(1, (len(items) + kb.PER_PAGE - 1) // kb.PER_PAGE)
    page = max(0, min(page, pages - 1))
    return t("mpl_intro", lang, n=len(items), page=page + 1, pages=pages)


async def _show(
    event: Message | CallbackQuery, lang: str, page: int = 0, *, select: bool = False
) -> None:
    user_id = event.from_user.id
    items = await storage.a(storage.media_items, user_id)

    if not items:
        picked.clear(user_id)
        text, markup = t("mpl_empty", lang), kb.media_playlist_empty(lang)
    elif select:
        chosen = {i for i in picked.get(user_id) if any(it["id"] == i for it in items)}
        text = t("pl_select_hint", lang, k=len(chosen), n=len(items))
        markup = kb.media_playlist_page(lang, items, page, select=True, selected=chosen)
    else:
        text, markup = _text(items, page, lang), kb.media_playlist_page(lang, items, page)

    if isinstance(event, CallbackQuery):
        await edit_or_send(event, text, markup)
    else:
        await event.answer(text, reply_markup=markup)


async def open_section(message: Message, lang: str) -> None:
    await _show(message, lang)


@router.callback_query(F.data == "nav:mpl")
async def cb_open(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    await callback.answer()
    await _show(callback, lang)


@router.callback_query(F.data.startswith("mplp:"))
async def cb_page(callback: CallbackQuery, lang: str) -> None:
    try:
        page = int(callback.data.split(":", 1)[1])
    except ValueError:
        await callback.answer()
        return
    await callback.answer()
    await _show(callback, lang, page)


# ──────────────────── saqlangan havolani qayta ochish ───────────────

@router.callback_query(F.data.startswith("mplt:"))
async def cb_open_item(callback: CallbackQuery, lang: str) -> None:
    """Havolani qaytadan tahlil qilib, format tugmalarini chiqaradi."""
    try:
        item_id = int(callback.data.split(":", 1)[1])
    except ValueError:
        await callback.answer()
        return

    item = await storage.a(storage.media_get, callback.from_user.id, item_id)
    if item is None:
        await callback.answer(t("mpl_gone", lang), show_alert=True)
        return

    await callback.answer()
    message = callback.message
    if message is None:
        return

    loader = Loader(message, t("mpl_opening", lang), frames="spinner", interval=0.4)
    await loader.start()
    try:
        info = await downloader.get_info(item["url"])
    except Exception:
        info = None
    finally:
        with contextlib.suppress(Exception):
            await loader.stop()

    if info is None:
        await message.answer(t("dl_unsupported", lang), reply_markup=kb.media_playlist_empty(lang))
        return

    token = storage.put_token(
        {
            "url": item["url"],
            "platform": info.platform,
            "platform_name": info.platform_name,
            "icon": info.icon,
            "title": info.title,
            "uploader": info.uploader,
            "duration": info.duration,
            "duration_str": info.duration_str,
            "views_str": info.views_str,
            "images": info.images,
            "has_video": info.has_video,
            "has_audio": info.has_audio,
            "qualities": [
                {"height": q.height, "size": q.size, "fps": q.fps} for q in info.qualities
            ],
            "used": set(),
        }
    )

    await message.answer(
        t(
            "dl_found",
            lang,
            icon=info.icon,
            platform=info.platform_name,
            title=f"📌 <b>{html.escape(info.title[:120])}</b>",
        ),
        reply_markup=kb.download_formats(lang, token),
    )


# ─────────────────────────── o'chirish ──────────────────────────────

@router.callback_query(F.data.startswith("mpld:"))
async def cb_delete(callback: CallbackQuery, lang: str) -> None:
    try:
        _, raw_id, raw_page = callback.data.split(":", 2)
        item_id, page = int(raw_id), int(raw_page)
    except ValueError:
        await callback.answer()
        return

    removed = await storage.a(storage.media_remove, callback.from_user.id, item_id)
    await callback.answer(t("mpl_removed" if removed else "mpl_gone", lang))
    await _show(callback, lang, page)


# ────────────────────── belgilab o'chirish ──────────────────────────

def _page_of(data: str) -> int:
    try:
        return int(data.split(":")[-1])
    except ValueError:
        return 0


@router.callback_query(F.data.startswith("mplsel:"))
async def cb_select_on(callback: CallbackQuery, lang: str) -> None:
    picked.clear(callback.from_user.id)
    await callback.answer()
    await _show(callback, lang, _page_of(callback.data), select=True)


@router.callback_query(F.data.startswith("mplsoff:"))
async def cb_select_off(callback: CallbackQuery, lang: str) -> None:
    picked.clear(callback.from_user.id)
    await callback.answer()
    await _show(callback, lang, _page_of(callback.data))


@router.callback_query(F.data.startswith("mplsp:"))
async def cb_select_page(callback: CallbackQuery, lang: str) -> None:
    await callback.answer()
    await _show(callback, lang, _page_of(callback.data), select=True)


@router.callback_query(F.data.startswith("mplsx:"))
async def cb_select_toggle(callback: CallbackQuery, lang: str) -> None:
    try:
        _, raw_id, raw_page = callback.data.split(":", 2)
        item_id, page = int(raw_id), int(raw_page)
    except ValueError:
        await callback.answer()
        return
    picked.toggle(callback.from_user.id, item_id)
    await callback.answer()
    await _show(callback, lang, page, select=True)


@router.callback_query(F.data.startswith("mplsall:"))
async def cb_select_all(callback: CallbackQuery, lang: str) -> None:
    items = await storage.a(storage.media_items, callback.from_user.id)
    picked.set_all(callback.from_user.id, [i["id"] for i in items])
    await callback.answer()
    await _show(callback, lang, _page_of(callback.data), select=True)


@router.callback_query(F.data.startswith("mplsdel:"))
async def cb_select_delete(callback: CallbackQuery, lang: str) -> None:
    chosen = picked.get(callback.from_user.id)
    if not chosen:
        await callback.answer(t("pl_none_selected", lang), show_alert=True)
        return

    removed = await storage.a(storage.media_remove_many, callback.from_user.id, chosen)
    picked.clear(callback.from_user.id)
    await callback.answer(t("pl_removed_many", lang, k=removed))
    await _show(callback, lang, _page_of(callback.data))


@router.callback_query(F.data == "mplc:ask")
async def cb_clear_ask(callback: CallbackQuery, lang: str) -> None:
    count = await storage.a(storage.media_count, callback.from_user.id)
    if not count:
        await callback.answer()
        await _show(callback, lang)
        return
    await callback.answer()
    await edit_or_send(
        callback, t("mpl_ask_clear", lang, n=count), kb.media_playlist_clear_confirm(lang)
    )


@router.callback_query(F.data == "mplc:yes")
async def cb_clear(callback: CallbackQuery, lang: str) -> None:
    await storage.a(storage.media_clear, callback.from_user.id)
    await callback.answer(t("mpl_cleared", lang))
    await _show(callback, lang)
