"""MediaGo — admin panelning asosiy ekrani: menyu, statistika, sozlamalar."""
from __future__ import annotations

import contextlib
import html

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from admin import keyboards as akb
from admin import texts as T
from admin.filters import IsAdmin
from config import ADMIN_IDS, MAX_FILE_MB, TIMEZONE, now_local, uses_postgres
from database import repo

# Statistikadagi vaqt tamg'asi — har «Yangilash» da o'zgaradi, shu sababli
# admin ma'lumot haqiqatan yangilanganiga ishonch hosil qiladi.
TIME_FMT = "%Y-%m-%d %H:%M:%S"

router = Router(name="admin.panel")
# ⛔️ Butun router faqat adminlar uchun — boshqa hech kim bu handler'larga tushmaydi
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


def _updated_at(data: dict) -> str:
    """Ma'lumot qachon o'qilgani. Baza javob bermasa — hozirgi vaqt."""
    moment = data.get("updated_at") or now_local()
    return moment.strftime(TIME_FMT)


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
        updated=_updated_at(data),
        total=data.get("total", 0),
        new_today=data.get("new_today", 0),
        active_today=data.get("active_today", 0),
        active_day=data.get("active_day", 0),
        active_week=data.get("active_week", 0),
        active_month=data.get("active_month", 0),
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
            try:
                await msg.edit_text(text, reply_markup=markup)
                return
            except TelegramBadRequest as e:
                # Matn aynan o'sha bo'lsa Telegram xato beradi — bu nosozlik emas.
                # Yangi xabar yubormaymiz, aks holda «Yangilash» har bosilganda
                # panel nusxasi qayta-qayta chiqib, chatni to'ldirib yuboradi.
                if "message is not modified" in str(e).lower():
                    return
            except Exception:
                pass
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

WEEKDAYS = ("Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya")


def _daily_table(series: list[dict]) -> str:
    """So'nggi kunlarni ustunli jadval qilib chiqaradi (monospace ichida)."""
    if not series:
        return "  ma'lumot yo'q"

    peak = max((row["downloads"] for row in series), default=0)
    lines = ["  sana    kun   yangi  yuklama"]
    for row in series:
        date = row["date"]
        # Eng ko'p yuklama bo'lgan kunni ko'zga tashlanadigan qilamiz
        mark = " ◀" if peak and row["downloads"] == peak else ""
        lines.append(
            f"  {date.strftime('%d.%m')}   {WEEKDAYS[date.weekday()]}"
            f"   {row['new']:>4}   {row['downloads']:>5}{mark}"
        )
    return "\n".join(lines)


@router.callback_query(F.data == "adm:stats")
async def cb_stats(callback: CallbackQuery) -> None:
    data = await repo.stats() or {}
    series = list(await repo.daily_series(7) or [])

    def n(key: str) -> int:
        return int(data.get(key, 0) or 0)

    text = T.STATS.format(
        updated=_updated_at(data),
        tz=TIMEZONE,
        total=n("total"),
        alive=n("alive"),
        banned=n("banned"),
        new_today=n("new_today"),
        new_yesterday=n("new_yesterday"),
        new_day=n("new_day"),
        new_week=n("new_week"),
        new_month=n("new_month"),
        active_today=n("active_today"),
        active_day=n("active_day"),
        active_week=n("active_week"),
        active_month=n("active_month"),
        downloads=n("downloads"),
        downloads_today=n("downloads_today"),
        downloads_yesterday=n("downloads_yesterday"),
        downloads_day=n("downloads_day"),
        downloads_week=n("downloads_week"),
        downloads_month=n("downloads_month"),
        referrals=n("referrals"),
        referrals_today=n("referrals_today"),
        referrals_week=n("referrals_week"),
        daily=_daily_table(series),
    )

    history = await repo.recent_broadcasts(3) or []
    if history:
        rows = [
            f"  • {b.sent}/{b.total} — {html.escape((b.preview or '')[:28])}"
            for b in history
        ]
        text += "\n\n📨 <b>Oxirgi ommaviy xabarlar</b>\n" + "\n".join(rows)

    await callback.answer("🔄 Yangilandi")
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
