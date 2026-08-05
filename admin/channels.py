"""MediaGo — admin: majburiy obuna kanallarini boshqarish."""
from __future__ import annotations

import contextlib
import html
import re

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from admin import keyboards as akb
from admin import texts as T
from admin.filters import IsAdmin
from admin.panel import _reply, show_panel
from admin.states import ChannelForm
from database import repo

router = Router(name="admin.channels")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


async def _view(event: CallbackQuery | Message) -> None:
    items = list(await repo.channels() or [])
    enabled = await repo.get_flag("force_sub_enabled")
    active = sum(1 for c in items if c.is_active)

    if items:
        lines = []
        for i, ch in enumerate(items, 1):
            mark = "🟢" if ch.is_active else "🔴"
            link = ch.link or "—"
            lines.append(f"{i}. {mark} <b>{html.escape(ch.label[:40])}</b>\n     <code>{ch.chat_id}</code> · {link}")
        listing = "\n".join(lines) + "\n"
    else:
        listing = "<i>Hozircha kanal qo'shilmagan.</i>\n"

    text = T.CHANNELS.format(
        state=T.state_label(enabled),
        count=len(items),
        active=active,
        list=listing,
    )
    await _reply(event, text, akb.channels(items, enabled))


@router.callback_query(F.data == "adm:channels")
async def cb_channels(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    await _view(callback)


@router.callback_query(F.data == "adm:ch:toggle_all")
async def cb_toggle_all(callback: CallbackQuery) -> None:
    new = await repo.toggle_flag("force_sub_enabled")
    await callback.answer("🟢 Majburiy obuna yoqildi" if new else "🔴 O'chirildi")
    await _view(callback)


@router.callback_query(F.data.startswith("adm:ch:tg:"))
async def cb_toggle_channel(callback: CallbackQuery) -> None:
    channel_id = int(callback.data.rsplit(":", 1)[1])
    await repo.toggle_channel(channel_id)
    await callback.answer()
    await _view(callback)


@router.callback_query(F.data.startswith("adm:ch:rm:"))
async def cb_remove_channel(callback: CallbackQuery) -> None:
    channel_id = int(callback.data.rsplit(":", 1)[1])
    await repo.remove_channel(channel_id)
    await callback.answer(T.CHANNEL_REMOVED)
    await _view(callback)


@router.callback_query(F.data == "adm:ch:add")
async def cb_add_channel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ChannelForm.waiting_channel)
    await callback.answer()
    await _reply(callback, T.CHANNEL_ASK, akb.cancel("adm:channels"))


def normalize_channel(raw: str) -> str | int | None:
    """«@kanal», «-100…», «https://t.me/kanal», «t.me/+invite» — hammasini qabul qiladi."""
    raw = (raw or "").strip()
    if not raw:
        return None

    # to'liq havolani username ga aylantiramiz
    match = re.match(r"^(?:https?://)?(?:www\.)?t(?:elegram)?\.me/(.+)$", raw, re.IGNORECASE)
    if match:
        raw = match.group(1).split("?")[0].strip("/")
        if raw.startswith("+") or raw.startswith("joinchat/"):
            return None       # shaxsiy taklif havolasi — username yo'q, ID kerak

    if raw.lstrip("-").isdigit():
        return int(raw)
    raw = raw.lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9_]{4,32}", raw):
        return None
    return "@" + raw


@router.message(ChannelForm.waiting_channel, F.text)
async def on_channel(message: Message, state: FSMContext, bot: Bot) -> None:
    target = normalize_channel(message.text or "")
    if target is None:
        await message.answer(
            T.CHANNEL_ERROR.format(
                err="Kanal manzili tushunarsiz.\n\nQabul qilinadi: @username, "
                    "https://t.me/username yoki -100… ko'rinishidagi ID.\n"
                    "Yopiq kanal uchun uning raqamli ID sini yuboring."
            ),
            reply_markup=akb.cancel("adm:channels"),
        )
        return

    try:
        chat = await bot.get_chat(target)
        # bot administrator ekanini tekshiramiz — aks holda obunani ko'ra olmaydi
        me = await bot.get_me()
        member = await bot.get_chat_member(chat.id, me.id)
        if member.status not in {"administrator", "creator"}:
            raise RuntimeError("Bot bu kanalda administrator emas")

        invite = chat.invite_link
        if not invite and not chat.username:
            with contextlib.suppress(Exception):
                invite = await bot.export_chat_invite_link(chat.id)

        await repo.add_channel(
            chat_id=chat.id,
            username=chat.username,
            title=chat.title or chat.full_name or str(chat.id),
            invite_link=invite,
        )
    except Exception as e:
        await message.answer(
            T.CHANNEL_ERROR.format(err=html.escape(str(e)[:200])),
            reply_markup=akb.cancel("adm:channels"),
        )
        return

    await state.clear()
    await message.answer(T.CHANNEL_ADDED.format(title=html.escape(chat.title or str(chat.id))))
    await _view(message)


@router.message(ChannelForm.waiting_channel)
async def on_channel_invalid(message: Message) -> None:
    await message.answer(T.INVALID, reply_markup=akb.cancel("adm:channels"))
