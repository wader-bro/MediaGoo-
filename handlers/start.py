"""MediaGo — /start, til tanlash, asosiy menyu, yordam va bot haqida."""
from __future__ import annotations

import asyncio
import contextlib

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import ADMIN_USERNAME, ASSETS_DIR, EFFECTS, owner_id
from core import storage
from core.animations import Loader
from core.i18n import LANGUAGES, t
from core.ui import cached_file, edit_or_send, remember_file
from keyboards import kb

router = Router(name="start")

INTRO_MP4 = ASSETS_DIR / "intro.mp4"   # yengilroq va sifatliroq — birinchi tanlov
INTRO_GIF = ASSETS_DIR / "intro.gif"
LOGO = ASSETS_DIR / "logo.png"


def _intro_media():
    for path in (INTRO_MP4, INTRO_GIF):
        if path.exists():
            return path
    return None


# ──────────────────────────── /start ────────────────────────────────

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, lang: str, lang_chosen: bool) -> None:
    await state.clear()

    # `/start ref_<id>` — referal havolasi bo'lsa taklifni qayd etamiz.
    # Qolgan /start oqimi avvalgidek davom etadi.
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) > 1:
        from handlers.referral import capture_referral
        with contextlib.suppress(Exception):
            await capture_referral(message, parts[1].strip())

    if not lang_chosen:
        await ask_language(message, lang, first=True)
        return
    await send_intro(message, lang, name=message.from_user.first_name)


async def ask_language(message: Message, lang: str, *, first: bool = False) -> None:
    await message.answer(
        t("choose_lang", lang),
        reply_markup=kb.languages(None if first else lang),
    )


async def send_intro(message: Message, lang: str, *, name: str | None = None) -> None:
    """Kirish ekrani: qisqa animatsiya → GIF + tavsif → menyu.

    `name` — foydalanuvchi ismi. Callback'dan chaqirilganda `message.from_user`
    bot bo'lgani uchun ismni tashqaridan uzatish shart.
    """
    # 1) kichik "yuklanmoqda" animatsiyasi
    loader = Loader(message, "<b>MediaGo</b> ishga tushmoqda…", frames="spark", interval=0.32)
    await loader.start()
    await asyncio.sleep(1.3)
    await loader.stop()

    caption = t("start_caption", lang, name=name or "do'stim")

    # Pastki (reply) klaviatura guruhda barcha a'zolarga ko'rinadi —
    # shuning uchun uni faqat shaxsiy chatda qo'yamiz.
    private = message.chat.type == "private"
    bottom = kb.reply_menu(lang) if private else None

    sent: Message | None = None
    intro = _intro_media()
    if intro is not None:
        with contextlib.suppress(Exception):
            sent = await message.answer_animation(
                animation=cached_file(intro),
                caption=caption,
                reply_markup=bottom,
                message_effect_id=EFFECTS["party"] if private else None,
            )
            remember_file(intro, sent)
    if sent is None and LOGO.exists():
        with contextlib.suppress(Exception):
            sent = await message.answer_photo(
                photo=cached_file(LOGO),
                caption=caption,
                reply_markup=bottom,
            )
            remember_file(LOGO, sent)
    if sent is None:
        await message.answer(caption, reply_markup=bottom)

    # 2) asosiy menyu — alohida xabar (inline tugmalar bilan)
    await asyncio.sleep(0.25)
    await message.answer(t("main_menu", lang), reply_markup=kb.main_menu(lang))


# ─────────────────────────── til tanlash ────────────────────────────

@router.message(Command("lang", "language", "til"))
async def cmd_lang(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await ask_language(message, lang)


@router.callback_query(F.data == "nav:lang")
async def cb_lang(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    await callback.answer()
    await edit_or_send(callback, t("choose_lang", lang), kb.languages(lang))


@router.callback_query(F.data.startswith("lang:"))
async def cb_set_lang(callback: CallbackQuery, state: FSMContext) -> None:
    code = callback.data.split(":", 1)[1]
    if code not in LANGUAGES:
        await callback.answer("?")
        return

    await storage.a(storage.set_lang, callback.from_user.id, code)
    await state.clear()
    done = t("lang_changed", code, language=LANGUAGES[code])
    await callback.answer(done.replace("<b>", "").replace("</b>", ""))

    await edit_or_send(callback, done, None)
    await asyncio.sleep(0.3)
    if callback.message:
        await send_intro(callback.message, code, name=callback.from_user.first_name)


# ─────────────────────────── menyu / yordam ─────────────────────────

@router.message(Command("menu", "home"))
async def cmd_menu(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await message.answer(t("main_menu", lang), reply_markup=kb.main_menu(lang))


@router.callback_query(F.data.in_({"nav:home", "nav:cancel"}))
async def cb_home(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    await callback.answer(t("canceled", lang) if callback.data == "nav:cancel" else None)
    await edit_or_send(callback, t("main_menu", lang), kb.main_menu(lang))


@router.message(Command("help"))
async def cmd_help(message: Message, lang: str) -> None:
    await message.answer(t("help", lang), reply_markup=kb.back_home(lang))


@router.callback_query(F.data == "nav:help")
async def cb_help(callback: CallbackQuery, lang: str) -> None:
    await callback.answer()
    await edit_or_send(callback, t("help", lang), kb.back_home(lang))


async def _creator() -> str:
    """Bot yaratuvchisining @username'i.

    Avval `.env` dagi ADMIN_USERNAME, u bo'lmasa bazadagi asosiy adminning
    username'i olinadi (admin botdan foydalangan bo'lsa saqlanib qolgan).
    """
    name = ADMIN_USERNAME or await storage.a(storage.username_of, owner_id())
    return f"@{name}" if name else "—"


async def _about_text(lang: str) -> str:
    users = await storage.a(storage.users_count)
    downloads = await storage.a(storage.get_stat, "downloads")
    return t("about", lang, users=users, downloads=downloads, creator=await _creator())


@router.callback_query(F.data == "nav:about")
async def cb_about(callback: CallbackQuery, lang: str) -> None:
    await callback.answer()
    await edit_or_send(callback, await _about_text(lang), kb.back_home(lang))


# ────────────────────────── playlistlar ─────────────────────────────

@router.callback_query(F.data == "nav:pls")
async def cb_playlists(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    """Bosh menyudagi «Playlistlar»: musiqa va video playlistlariga yo'l."""
    await state.clear()
    await callback.answer()
    await edit_or_send(callback, t("pls_intro", lang), kb.playlists_hub(lang))


@router.message(Command("playlists", "playlist"))
async def cmd_playlists(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await message.answer(t("pls_intro", lang), reply_markup=kb.playlists_hub(lang))


# ─────────────────── pastki (reply) klaviatura tugmalari ────────────

@router.message(F.text.func(lambda s: kb.match_menu(s) is not None))
async def reply_menu_router(message: Message, state: FSMContext, lang: str) -> None:
    key = kb.match_menu(message.text)
    await state.clear()

    if key == "menu_lang":
        await ask_language(message, lang)
    elif key == "menu_help":
        await message.answer(t("help", lang), reply_markup=kb.back_home(lang))
    elif key == "menu_playlists":
        await message.answer(t("pls_intro", lang), reply_markup=kb.playlists_hub(lang))
    elif key == "menu_about":
        await message.answer(await _about_text(lang), reply_markup=kb.back_home(lang))
    elif key == "menu_download":
        from handlers.download import open_section as open_dl
        await open_dl(message, state, lang)
    elif key == "menu_music":
        from handlers.music import open_section as open_mu
        await open_mu(message, lang)
    elif key == "menu_circle":
        from handlers.circle import open_section as open_ci
        await open_ci(message, state, lang)
    elif key == "menu_nick":
        from handlers.nickname import open_section as open_ni
        await open_ni(message, lang)
