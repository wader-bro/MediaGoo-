"""MediaGo — admin: foydalanuvchilarni ko'rish, bloklash va blokdan chiqarish."""
from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from admin import keyboards as akb
from admin import texts as T
from admin.filters import IsAdmin
from admin.panel import _reply
from admin.states import UserForm
from config import ADMIN_IDS
from database import repo

router = Router(name="admin.users")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


def _display(user) -> str:
    return user.full_name or (f"@{user.username}" if user.username else str(user.id))


def _dt(value) -> str:
    return value.strftime("%Y-%m-%d %H:%M") if value else "—"


async def _view(event: CallbackQuery | Message) -> None:
    stats = await repo.stats() or {}
    banned = list(await repo.banned_users(10) or [])

    if banned:
        rows = [
            f"🚫 <code>{u.id}</code> {html.escape(_display(u)[:24])}"
            + (f" — {html.escape((u.ban_reason or '')[:24])}" if u.ban_reason else "")
            for u in banned
        ]
        listing = "<b>Bloklanganlar:</b>\n" + "\n".join(rows) + "\n"
    else:
        listing = "<i>Bloklangan foydalanuvchi yo'q.</i>\n"

    await _reply(
        event,
        T.USERS.format(total=stats.get("total", 0), banned=stats.get("banned", 0), banned_list=listing),
        akb.users(),
    )


@router.callback_query(F.data == "adm:users")
async def cb_users(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    await _view(callback)


# ─────────────────────── barcha foydalanuvchilar ────────────────────

@router.callback_query(F.data == "adm:us:noop")
async def cb_list_noop(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data.startswith("adm:us:list:"))
async def cb_list(callback: CallbackQuery, state: FSMContext) -> None:
    """Barcha foydalanuvchilar ro'yxati — sahifalab ko'rsatiladi."""
    await state.clear()
    try:
        page = max(0, int(callback.data.rsplit(":", 1)[1]))
    except ValueError:
        await callback.answer()
        return

    per = akb.USERS_PER_PAGE
    total = await repo.users_total() or 0
    if not total:
        await callback.answer()
        await _reply(callback, T.USER_LIST_EMPTY, akb.back("adm:users"))
        return

    pages = max(1, (total + per - 1) // per)
    page = min(page, pages - 1)
    items = list(await repo.users_page(page * per, per) or [])

    rows = "\n".join(
        f"{page * per + i + 1}. {'🚫' if u.is_banned else '👤'} "
        f"<b>{html.escape(_display(u)[:26])}</b>\n"
        f"     <code>{u.id}</code> · 📥 {u.downloads or 0} · 🕐 {_dt(u.last_seen)}"
        for i, u in enumerate(items)
    )

    await callback.answer()
    await _reply(
        callback,
        T.USER_LIST.format(total=total, page=page + 1, pages=pages, rows=rows),
        akb.user_list(items, page, pages),
    )


@router.callback_query(F.data.startswith("adm:us:open:"))
async def cb_open(callback: CallbackQuery) -> None:
    """Ro'yxatdan foydalanuvchi kartasini ochadi."""
    try:
        user_id = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer()
        return

    user = await repo.get_user(user_id)
    if user is None:
        await callback.answer(T.USER_NOT_FOUND, show_alert=True)
        return
    await callback.answer()
    await _card(callback, user)


# ─────────────────────────── foydalanuvchi kartasi ──────────────────

async def _card(event: Message | CallbackQuery, user) -> None:
    referrer = f"<code>{user.referrer_id}</code>" if user.referrer_id else "—"
    text = T.USER_CARD.format(
        name=html.escape(_display(user)),
        id=user.id,
        username=f"@{html.escape(user.username)}" if user.username else "—",
        lang=user.lang or "—",
        downloads=user.downloads or 0,
        referrals=user.referral_count or 0,
        referrer=referrer,
        created=_dt(user.created_at),
        last_seen=_dt(user.last_seen),
        state="🚫 <b>Bloklangan</b>" + (f" ({html.escape(user.ban_reason)})" if user.ban_reason else "")
        if user.is_banned
        else "🟢 <b>Faol</b>",
    )
    markup = akb.user_card(user.id, user.is_banned)
    if isinstance(event, CallbackQuery):
        await _reply(event, text, markup)
    else:
        await event.answer(text, reply_markup=markup)


@router.callback_query(F.data == "adm:us:find")
async def cb_find(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserForm.waiting_lookup)
    await callback.answer()
    await _reply(callback, T.USER_ASK_LOOKUP, akb.cancel("adm:users"))


@router.message(UserForm.waiting_lookup, F.text)
async def on_lookup(message: Message, state: FSMContext) -> None:
    user = await repo.find_user(message.text or "")
    await state.clear()
    if user is None:
        await message.answer(T.USER_NOT_FOUND, reply_markup=akb.back("adm:users"))
        return
    await _card(message, user)


# ───────────────────────────── bloklash ─────────────────────────────

@router.callback_query(F.data == "adm:us:ban")
async def cb_ban(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserForm.waiting_ban)
    await callback.answer()
    await _reply(callback, T.USER_ASK_BAN, akb.cancel("adm:users"))


@router.message(UserForm.waiting_ban, F.text)
async def on_ban(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    reason = None
    if ":" in raw:
        raw, reason = (part.strip() for part in raw.split(":", 1))

    user = await repo.find_user(raw)
    await state.clear()
    if user is None:
        await message.answer(T.USER_NOT_FOUND, reply_markup=akb.back("adm:users"))
        return
    if user.id == message.from_user.id:
        await message.answer(T.USER_SELF, reply_markup=akb.back("adm:users"))
        return
    if user.id in ADMIN_IDS:
        await message.answer(T.USER_ADMIN, reply_markup=akb.back("adm:users"))
        return

    await repo.set_ban(user.id, True, reason)
    await message.answer(T.USER_BANNED.format(name=html.escape(_display(user))))
    await _view(message)


@router.callback_query(F.data.startswith("adm:us:ban_id:"))
async def cb_ban_id(callback: CallbackQuery) -> None:
    user_id = int(callback.data.rsplit(":", 1)[1])
    if user_id == callback.from_user.id:
        await callback.answer(T.USER_SELF, show_alert=True)
        return
    if is_admin_id(user_id):
        await callback.answer(T.USER_ADMIN, show_alert=True)
        return
    await repo.set_ban(user_id, True, None)
    await callback.answer("🚫 Bloklandi")
    user = await repo.get_user(user_id)
    if user:
        await _card(callback, user)


# ──────────────────────── blokdan chiqarish ─────────────────────────

@router.callback_query(F.data == "adm:us:unban")
async def cb_unban(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserForm.waiting_unban)
    await callback.answer()
    await _reply(callback, T.USER_ASK_UNBAN, akb.cancel("adm:users"))


@router.message(UserForm.waiting_unban, F.text)
async def on_unban(message: Message, state: FSMContext) -> None:
    user = await repo.find_user(message.text or "")
    await state.clear()
    if user is None:
        await message.answer(T.USER_NOT_FOUND, reply_markup=akb.back("adm:users"))
        return
    await repo.set_ban(user.id, False)
    await message.answer(T.USER_UNBANNED.format(name=html.escape(_display(user))))
    await _view(message)


@router.callback_query(F.data.startswith("adm:us:unban_id:"))
async def cb_unban_id(callback: CallbackQuery) -> None:
    user_id = int(callback.data.rsplit(":", 1)[1])
    await repo.set_ban(user_id, False)
    await callback.answer("✅ Blokdan chiqarildi")
    user = await repo.get_user(user_id)
    if user:
        await _card(callback, user)


def is_admin_id(user_id: int) -> bool:
    return user_id in ADMIN_IDS
