"""MediaGo — foydalanuvchi uchun referal bo'limi va majburiy obuna tekshiruvi."""
from __future__ import annotations

import contextlib
import html
from urllib.parse import quote

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from core.i18n import t
from core.ui import edit_or_send
from database import repo
from keyboards import kb
from services import subscription

router = Router(name="referral")

MEDALS = ("🥇", "🥈", "🥉")


async def referral_link(bot: Bot, user_id: int) -> str:
    me = await bot.me()
    return f"https://t.me/{me.username}?start=ref_{user_id}"


def _name(username: str | None, full_name: str | None, uid: int) -> str:
    if username:
        return f"@{html.escape(username)}"
    if full_name:
        return html.escape(full_name[:22])
    return f"ID {str(uid)[:4]}…"


# ─────────────────── deep-link orqali taklifni qayd etish ───────────

async def capture_referral(message: Message, payload: str | None) -> None:
    """`/start ref_<id>` bo'lsa taklifni yozib qo'yadi va taklif qilganga xabar beradi.

    Mavjud /start oqimini o'zgartirmaydi — faqat qo'shimcha amal bajaradi.
    """
    if not payload or not payload.startswith("ref_"):
        return
    if not repo.DB_READY or not await repo.get_flag("referral_enabled"):
        return

    raw = payload[4:]
    if not raw.isdigit():
        return

    referrer_id = int(raw)
    invited = message.from_user
    if referrer_id == invited.id:
        return

    ok = await repo.register_referral(referrer_id, invited.id)
    if not ok:
        return

    stats = await repo.referral_stats(referrer_id) or {}
    count = stats.get("count", 0)

    # taklif qilganni xabardor qilamiz
    with contextlib.suppress(Exception):
        lang = await repo.get_user(referrer_id)
        code = (lang.lang if lang else None) or "uz"
        await message.bot.send_message(
            referrer_id,
            t("ref_joined", code, name=html.escape(invited.first_name or "Foydalanuvchi"), count=count),
        )
        # mukofotga yetgan bo'lsa — tabriklaymiz
        for threshold, title in stats.get("earned", []):
            if threshold == count:
                await message.bot.send_message(referrer_id, t("ref_reward", code, title=html.escape(title)))
                break


# ─────────────────────────── referal bo'limi ────────────────────────

def _panel_kb(lang: str, link: str) -> InlineKeyboardMarkup:
    share = f"https://t.me/share/url?url={quote(link)}&text={quote(t('ref_share_text', lang))}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("ref_btn_share", lang), url=share)],
            [
                InlineKeyboardButton(text=t("ref_btn_board", lang), callback_data="ref:board"),
                InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home"),
            ],
        ]
    )


async def show_referral(event: Message | CallbackQuery, lang: str) -> None:
    user = event.from_user
    bot = event.bot

    if not repo.DB_READY or not await repo.get_flag("referral_enabled"):
        text, markup = t("ref_disabled", lang), kb.back_home(lang)
        if isinstance(event, CallbackQuery):
            await edit_or_send(event, text, markup)
        else:
            await event.answer(text, reply_markup=markup)
        return

    await repo.upsert_user(user.id, user.username, user.full_name, lang)
    stats = await repo.referral_stats(user.id) or {}
    link = await referral_link(bot, user.id)

    # Keyingi mukofot bo'lsa ko'rsatamiz; hammasi olingan bo'lsa — hech narsa
    # yozmaymiz (ortiqcha «barcha mukofotlarni oldingiz» xabari kerak emas).
    nxt = stats.get("next")
    next_line = (
        t("ref_next", lang, title=html.escape(nxt[1]), left=nxt[0] - stats.get("count", 0))
        if nxt
        else ""
    )

    text = t(
        "ref_intro",
        lang,
        count=stats.get("count", 0),
        rank=stats.get("rank") or "—",
        next=next_line,
        link=link,
    )
    markup = _panel_kb(lang, link)

    if isinstance(event, CallbackQuery):
        await edit_or_send(event, text, markup)
    else:
        await event.answer(text, reply_markup=markup)


@router.message(Command("ref", "referral", "invite"))
async def cmd_ref(message: Message, lang: str) -> None:
    await show_referral(message, lang)


@router.callback_query(F.data == "nav:ref")
async def cb_ref(callback: CallbackQuery, lang: str) -> None:
    await callback.answer()
    await show_referral(callback, lang)


@router.callback_query(F.data == "ref:board")
async def cb_board(callback: CallbackQuery, lang: str) -> None:
    await callback.answer()
    board = list(await repo.leaderboard(10) or [])
    stats = await repo.referral_stats(callback.from_user.id) or {}

    if board:
        rows = "\n".join(
            f"{MEDALS[i] if i < 3 else f'{i + 1}.'} {_name(u, f, uid)} — <b>{c}</b>"
            for i, (uid, u, f, c) in enumerate(board)
        )
    else:
        rows = t("ref_board_empty", lang)

    await edit_or_send(
        callback,
        t("ref_board", lang, rows=rows, count=stats.get("count", 0)),
        _panel_kb(lang, await referral_link(callback.bot, callback.from_user.id)),
    )


# ───────────────────── majburiy obunani tekshirish ──────────────────

@router.callback_query(F.data == "sub:check")
async def cb_check_sub(callback: CallbackQuery, lang: str) -> None:
    missing = await subscription.missing_channels(callback.bot, callback.from_user.id)
    if missing:
        await callback.answer(t("sub_not_yet", lang), show_alert=True)
        return

    await subscription.mark_subscribed(callback.from_user.id, True)
    await callback.answer(t("sub_ok", lang), show_alert=True)
    with contextlib.suppress(Exception):
        await callback.message.delete()
    await callback.message.answer(t("main_menu", lang), reply_markup=kb.main_menu(lang))
