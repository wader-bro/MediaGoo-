"""MediaGo — 4-bo'lim: nickname (taxallus) yaratish."""
from __future__ import annotations

import asyncio
import html

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import EFFECTS
from core import storage
from core.animations import Loader
from core.i18n import t
from core.states import Nick
from core.ui import edit_or_send
from keyboards import kb
from services import nickname as ng

router = Router(name="nickname")

KIND_META = {
    "style": ("✨", "ni_btn_style", ng.styled),
    "decor": ("💠", "ni_btn_decor", ng.decor),
    "gaming": ("🎮", "ni_btn_gaming", ng.gaming),
}


# ──────────────────────────── bo'lim ────────────────────────────────

async def open_section(message: Message, lang: str) -> None:
    await message.answer(t("ni_intro", lang), reply_markup=kb.nick_menu(lang))


@router.callback_query(F.data == "nav:ni")
async def cb_open(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    await callback.answer()
    await edit_or_send(callback, t("ni_intro", lang), kb.nick_menu(lang))


# ──────────────────────────── tur tanlash ───────────────────────────

@router.callback_query(F.data.startswith("ni:"))
async def cb_kind(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    kind = callback.data.split(":", 1)[1]
    await callback.answer()

    if kind == "random":
        await state.clear()
        if callback.message:
            await _show_random(callback.message, lang, edit_target=callback)
        return

    if kind not in KIND_META:
        return

    await state.set_state(Nick.waiting_name)
    await state.update_data(kind=kind)
    await edit_or_send(callback, t("ni_ask_name", lang), kb.cancel_home(lang))


@router.callback_query(F.data.startswith("nir:"))
async def cb_more(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    """«Yana yasash» — oldingi so'z bilan qayta generatsiya."""
    kind = callback.data.split(":", 1)[1]
    await callback.answer()
    if callback.message is None:
        return

    if kind == "random":
        await _show_random(callback.message, lang, edit_target=callback)
        return

    data = await state.get_data()
    name = data.get("name")
    if not name:
        await state.set_state(Nick.waiting_name)
        await state.update_data(kind=kind)
        await edit_or_send(callback, t("ni_ask_name", lang), kb.cancel_home(lang))
        return

    await _show_result(callback.message, name, kind, lang, edit_target=callback)


# ──────────────────────────── ism qabul qilish ──────────────────────

@router.message(Nick.waiting_name, F.text)
async def on_name(message: Message, state: FSMContext, lang: str) -> None:
    name = (message.text or "").strip()

    # foydalanuvchi bu bo'limda turib havola yuborsa — yuklovchiga uzatamiz
    from services.downloader import find_url

    if find_url(name):
        from handlers.download import handle_link
        await state.clear()
        await handle_link(message, state, lang)
        return

    if not ng.valid_name(name):
        await message.answer(t("ni_ascii_only", lang), reply_markup=kb.cancel_home(lang))
        return

    data = await state.get_data()
    kind = data.get("kind", "style")
    await state.update_data(name=name)
    await _show_result(message, name, kind, lang)


# ──────────────────────────── chiqarish ─────────────────────────────

async def _show_result(
    message: Message, name: str, kind: str, lang: str, *, edit_target: CallbackQuery | None = None
) -> None:
    icon, label_key, generator = KIND_META.get(kind, KIND_META["style"])

    loader = Loader(message, t("ni_generating", lang), frames="spark", interval=0.25)
    await loader.start()
    await asyncio.sleep(0.7)
    items = generator(name)
    await loader.stop()

    text = t(
        "ni_result",
        lang,
        icon=icon,
        kind=t(label_key, lang).split(" ", 1)[-1],
        name=html.escape(name),
        items=ng.as_html_list(items),
    )
    markup = kb.nick_result(lang, kind)

    if edit_target is not None:
        await edit_or_send(edit_target, text, markup)
    else:
        await message.answer(
            text,
            reply_markup=markup,
            message_effect_id=EFFECTS["party"] if message.chat.type == "private" else None,
        )
    await storage.a(storage.bump, "nicknames")


async def _show_random(message: Message, lang: str, *, edit_target: CallbackQuery | None = None) -> None:
    loader = Loader(message, t("ni_generating", lang), frames="spark", interval=0.25)
    await loader.start()
    await asyncio.sleep(0.6)
    items = ng.random_nicks(12)
    await loader.stop()

    text = t("ni_random_result", lang, items=ng.as_html_list(items))
    markup = kb.nick_result(lang, "random")

    if edit_target is not None:
        await edit_or_send(edit_target, text, markup)
    else:
        await message.answer(text, reply_markup=markup)
    await storage.a(storage.bump, "nicknames")
