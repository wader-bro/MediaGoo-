"""MediaGo — foydalanuvchi playlisti.

Musiqa bo'limidan yuklab olingan har bir qo'shiq shu yerga avtomatik
qo'shiladi. Foydalanuvchi ularni qayta tinglashi yoki o'chirishi mumkin.
"""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from core import storage
from core.i18n import t
from core.selection import Selection
from core.ui import edit_or_send
from keyboards import kb

router = Router(name="playlist")

# Belgilab o'chirish uchun tanlangan qo'shiqlar (foydalanuvchi bo'yicha)
picked = Selection()


def _text(items: list[dict], page: int, lang: str) -> str:
    pages = max(1, (len(items) + kb.PER_PAGE - 1) // kb.PER_PAGE)
    page = max(0, min(page, pages - 1))
    return t("pl_intro", lang, n=len(items), page=page + 1, pages=pages)


async def _show(
    event: Message | CallbackQuery, lang: str, page: int = 0, *, select: bool = False
) -> None:
    user_id = event.from_user.id
    items = await storage.a(storage.playlist_items, user_id)

    if not items:
        picked.clear(user_id)
        text, markup = t("pl_empty", lang), kb.playlist_empty(lang)
    elif select:
        chosen = {i for i in picked.get(user_id) if any(it["id"] == i for it in items)}
        text = t("pl_select_hint", lang, k=len(chosen), n=len(items))
        markup = kb.playlist_page(lang, items, page, select=True, selected=chosen)
    else:
        text, markup = _text(items, page, lang), kb.playlist_page(lang, items, page)

    if isinstance(event, CallbackQuery):
        await edit_or_send(event, text, markup)
    else:
        await event.answer(text, reply_markup=markup)


async def open_section(message: Message, lang: str) -> None:
    await _show(message, lang)


@router.callback_query(F.data == "nav:pl")
async def cb_open(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    await callback.answer()
    await _show(callback, lang)


@router.callback_query(F.data.startswith("plp:"))
async def cb_page(callback: CallbackQuery, lang: str) -> None:
    """Sahifani almashtirish."""
    try:
        page = int(callback.data.split(":", 1)[1])
    except ValueError:
        await callback.answer()
        return
    await callback.answer()
    await _show(callback, lang, page)


# ────────────────────────── qayta tinglash ──────────────────────────

@router.callback_query(F.data.startswith("plt:"))
async def cb_play(callback: CallbackQuery, lang: str) -> None:
    try:
        item_id = int(callback.data.split(":", 1)[1])
    except ValueError:
        await callback.answer()
        return

    item = await storage.a(storage.playlist_get, callback.from_user.id, item_id)
    if item is None:
        await callback.answer(t("pl_gone", lang), show_alert=True)
        return

    await callback.answer()
    if callback.message is None:
        return

    # Playlistdagi qo'shiq — «playlistga yuklash» tugmasi kerak emas
    from handlers.music import send_track

    await send_track(callback.message, item, callback.from_user.id, lang, offer_save=False)


# ─────────────────────────── o'chirish ──────────────────────────────

@router.callback_query(F.data.startswith("pld:"))
async def cb_delete(callback: CallbackQuery, lang: str) -> None:
    """Bitta qo'shiqni playlistdan o'chiradi va ro'yxatni joyida yangilaydi."""
    try:
        _, raw_id, raw_page = callback.data.split(":", 2)
        item_id, page = int(raw_id), int(raw_page)
    except ValueError:
        await callback.answer()
        return

    removed = await storage.a(storage.playlist_remove, callback.from_user.id, item_id)
    await callback.answer(t("pl_removed", lang) if removed else t("pl_gone", lang))
    await _show(callback, lang, page)


# ────────────────────── belgilab o'chirish ──────────────────────────

def _page_of(data: str) -> int:
    try:
        return int(data.split(":")[-1])
    except ValueError:
        return 0


@router.callback_query(F.data.startswith("plsel:"))
async def cb_select_on(callback: CallbackQuery, lang: str) -> None:
    """Belgilash rejimini yoqadi."""
    picked.clear(callback.from_user.id)
    await callback.answer()
    await _show(callback, lang, _page_of(callback.data), select=True)


@router.callback_query(F.data.startswith("plsoff:"))
async def cb_select_off(callback: CallbackQuery, lang: str) -> None:
    picked.clear(callback.from_user.id)
    await callback.answer()
    await _show(callback, lang, _page_of(callback.data))


@router.callback_query(F.data.startswith("plsp:"))
async def cb_select_page(callback: CallbackQuery, lang: str) -> None:
    await callback.answer()
    await _show(callback, lang, _page_of(callback.data), select=True)


@router.callback_query(F.data.startswith("plsx:"))
async def cb_select_toggle(callback: CallbackQuery, lang: str) -> None:
    """Bitta qo'shiqni belgilaydi yoki belgisini oladi."""
    try:
        _, raw_id, raw_page = callback.data.split(":", 2)
        item_id, page = int(raw_id), int(raw_page)
    except ValueError:
        await callback.answer()
        return
    picked.toggle(callback.from_user.id, item_id)
    await callback.answer()
    await _show(callback, lang, page, select=True)


@router.callback_query(F.data.startswith("plsall:"))
async def cb_select_all(callback: CallbackQuery, lang: str) -> None:
    items = await storage.a(storage.playlist_items, callback.from_user.id)
    picked.set_all(callback.from_user.id, [i["id"] for i in items])
    await callback.answer()
    await _show(callback, lang, _page_of(callback.data), select=True)


@router.callback_query(F.data.startswith("plsdel:"))
async def cb_select_delete(callback: CallbackQuery, lang: str) -> None:
    """Belgilangan qo'shiqlarni birdaniga o'chiradi."""
    chosen = picked.get(callback.from_user.id)
    if not chosen:
        await callback.answer(t("pl_none_selected", lang), show_alert=True)
        return

    removed = await storage.a(storage.playlist_remove_many, callback.from_user.id, chosen)
    picked.clear(callback.from_user.id)
    await callback.answer(t("pl_removed_many", lang, k=removed))
    await _show(callback, lang, _page_of(callback.data))


@router.callback_query(F.data == "plc:ask")
async def cb_clear_ask(callback: CallbackQuery, lang: str) -> None:
    count = await storage.a(storage.playlist_count, callback.from_user.id)
    if not count:
        await callback.answer()
        await _show(callback, lang)
        return
    await callback.answer()
    await edit_or_send(callback, t("pl_ask_clear", lang, n=count), kb.playlist_clear_confirm(lang))


@router.callback_query(F.data == "plc:yes")
async def cb_clear(callback: CallbackQuery, lang: str) -> None:
    await storage.a(storage.playlist_clear, callback.from_user.id)
    await callback.answer(t("pl_cleared", lang))
    await _show(callback, lang)
