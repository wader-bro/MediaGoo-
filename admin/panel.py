"""MediaGo — admin panelning asosiy ekrani: menyu, statistika, sozlamalar."""
from __future__ import annotations

import contextlib
import html

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from admin import keyboards as akb
from admin import texts as T
from admin.filters import IsAdmin
from config import ADMIN_IDS, MAX_FILE_MB, uses_postgres
from database import repo

router = Router(name="admin.panel")
# ⛔️ Butun router faqat adminlar uchun — boshqa hech kim bu handler'larga tushmaydi
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


async def _panel_text(user_id: int, name: str) -> str:
    data = await repo.stats() or {}
    flags = {
        "force_sub": await repo.get_flag("force_sub_enabled"),
        "ads": await repo.get_flag("ads_enabled"),
        "referral": await repo.get_flag("referral_enabled"),
    }
    alive = repo.DB_READY and await repo.ping()
    return T.PANEL.format(
        name=html.escape(name or "Admin"),
        uid=user_id,
        db="PostgreSQL" if uses_postgres() else "SQLite (zaxira)",
        db_state="🟢" if alive else "🔴",
        total=data.get("total", 0),
        new_today=data.get("new_today", 0),
        active_day=data.get("active_day", 0),
        active_week=data.get("active_week", 0),
        downloads=data.get("downloads", 0),
        downloads_today=data.get("downloads_today", 0),
        referrals=data.get("referrals", 0),
        banned=data.get("banned", 0),
        force_sub="🟢" if flags["force_sub"] else "🔴",
        ads="🟢" if flags["ads"] else "🔴",
        referral="🟢" if flags["referral"] else "🔴",
    )


async def show_panel(event: Message | CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    user = event.from_user
    if not repo.DB_READY:
        await _reply(event, T.DB_DOWN, akb.back())
        return
    await _reply(event, await _panel_text(user.id, user.first_name), akb.panel())


async def _reply(event: Message | CallbackQuery, text: str, markup) -> None:
    if isinstance(event, CallbackQuery):
        msg = event.message
        if msg is None:
            return
        if msg.text is not None:
            with contextlib.suppress(Exception):
                await msg.edit_text(text, reply_markup=markup)
                return
        with contextlib.suppress(Exception):
            await msg.answer(text, reply_markup=markup)
        return
    await event.answer(text, reply_markup=markup)


# ─────────────────────────── kirish nuqtalari ───────────────────────

@router.message(Command("admin", "panel"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    await show_panel(message, state)


@router.callback_query(F.data == "adm:home")
async def cb_home(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await show_panel(callback, state)


@router.callback_query(F.data == "adm:close")
async def cb_close(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer("Panel yopildi")
    with contextlib.suppress(Exception):
        await callback.message.delete()


# ───────────────────────────── statistika ───────────────────────────

@router.callback_query(F.data == "adm:stats")
async def cb_stats(callback: CallbackQuery) -> None:
    await callback.answer()
    data = await repo.stats() or {}
    text = T.STATS.format(
        total=data.get("total", 0),
        new_today=data.get("new_today", 0),
        banned=data.get("banned", 0),
        active_day=data.get("active_day", 0),
        active_week=data.get("active_week", 0),
        active_month=data.get("active_month", 0),
        downloads=data.get("downloads", 0),
        downloads_today=data.get("downloads_today", 0),
        referrals=data.get("referrals", 0),
    )

    history = await repo.recent_broadcasts(3) or []
    if history:
        rows = [
            f"  • {b.sent}/{b.total} — {(b.preview or '')[:28]}"
            for b in history
        ]
        text += "\n\n<b>Oxirgi ommaviy xabarlar</b>\n" + "\n".join(rows)

    await _reply(callback, text, akb.refresh("stats"))


# ───────────────────────────── sozlamalar ───────────────────────────

SETTING_KEYS = ("force_sub_enabled", "ads_enabled", "referral_enabled", "maintenance")


async def _settings_view(event: CallbackQuery) -> None:
    flags = {key: await repo.get_flag(key) for key in SETTING_KEYS}
    text = T.SETTINGS.format(
        force_sub=T.state_label(flags["force_sub_enabled"]),
        ads=T.state_label(flags["ads_enabled"]),
        referral=T.state_label(flags["referral_enabled"]),
        maintenance=T.state_label(flags["maintenance"]),
        db="PostgreSQL" if uses_postgres() else "SQLite (zaxira)",
        limit=MAX_FILE_MB,
        admins=len(ADMIN_IDS),
    )
    await _reply(event, text, akb.settings(flags))


@router.callback_query(F.data == "adm:settings")
async def cb_settings(callback: CallbackQuery) -> None:
    await callback.answer()
    await _settings_view(callback)


@router.callback_query(F.data.startswith("adm:set:"))
async def cb_setting_toggle(callback: CallbackQuery) -> None:
    key = callback.data.split(":", 2)[2]
    if key not in SETTING_KEYS:
        await callback.answer()
        return
    new = await repo.toggle_flag(key)
    await callback.answer("🟢 Yoqildi" if new else "🔴 O'chirildi")
    await _settings_view(callback)
