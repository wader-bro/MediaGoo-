"""MediaGo — admin: administratorlarni boshqarish.

Ikki xil admin bor:

  👑 <b>asosiy</b>   — `.env` dagi `ADMIN_IDS`. Paneldan olib tashlab bo'lmaydi.
  🛡 <b>qo'shilgan</b> — shu bo'lim orqali qo'shilgan. Bazada saqlanadi
                         (`mg_settings` dagi `extra_admins` kaliti), shuning
                         uchun bot qayta ishga tushganda ham qoladi.

Ro'yxat `config.ADMIN_IDS` to'plamining ichida turadi va u butun bot bo'ylab
bitta obyekt — shuning uchun bu yerda qo'shilgan admin filtrlar, middleware
va boshqa bo'limlarda darhol kuchga kiradi.
"""
from __future__ import annotations

import contextlib
import html

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from admin import keyboards as akb
from admin import texts as T
from admin.filters import IsAdmin
from admin.panel import _reply
from admin.states import AdminForm
from config import ADMIN_IDS, OWNER_IDS, add_admin, is_owner, remove_admin
from database import repo

router = Router(name="admin.admins")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


# ─────────────────────────────── ro'yxat ────────────────────────────

async def _name_of(user_id: int) -> str:
    """Bazadagi ismi yoki @username; topilmasa — ID ning o'zi."""
    user = await repo.get_user(user_id)
    if user is None:
        return str(user_id)
    return user.full_name or (f"@{user.username}" if user.username else str(user_id))


async def _items() -> list[dict]:
    """Adminlar ro'yxati — avval asosiylar, keyin qo'shilganlar."""
    rows = [
        {"id": uid, "owner": is_owner(uid), "name": await _name_of(uid)}
        for uid in sorted(ADMIN_IDS)
    ]
    rows.sort(key=lambda r: (not r["owner"], r["id"]))
    return rows


async def _view(event: CallbackQuery | Message) -> None:
    items = await _items()
    owners = sum(1 for r in items if r["owner"])

    lines = []
    for i, row in enumerate(items, 1):
        mark = "👑" if row["owner"] else "🛡"
        lines.append(f"{i}. {mark} <b>{html.escape(row['name'][:32])}</b>\n     <code>{row['id']}</code>")
    listing = "\n".join(lines) + "\n" if lines else "<i>Admin yo'q.</i>\n"

    text = T.ADMINS.format(
        count=len(items),
        owners=owners,
        extra=len(items) - owners,
        list=listing,
    )
    if not repo.DB_READY:
        text += "\n\n" + T.ADMIN_DB_DOWN
    await _reply(event, text, akb.admins(items))


@router.callback_query(F.data == "adm:admins")
async def cb_admins(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    await _view(callback)


@router.callback_query(F.data == "adm:am:noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


# ──────────────────────────── admin qo'shish ────────────────────────

@router.callback_query(F.data == "adm:am:add")
async def cb_add(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminForm.waiting_admin)
    await callback.answer()
    await _reply(callback, T.ADMIN_ASK, akb.cancel("adm:admins"))


async def _resolve(raw: str, bot: Bot) -> tuple[int | None, str]:
    """«@username» yoki ID dan foydalanuvchini topadi → (id, ko'rinadigan nom)."""
    raw = (raw or "").strip()

    # Havola ko'rinishida ham yuborilishi mumkin: https://t.me/username
    for prefix in ("https://t.me/", "http://t.me/", "t.me/"):
        if raw.lower().startswith(prefix):
            raw = raw[len(prefix):]
            break
    raw = raw.strip().lstrip("@").strip("/")

    if raw.isdigit():
        user_id = int(raw)
        return user_id, await _name_of(user_id)

    # Bazadan qidiramiz — foydalanuvchi botdan foydalangan bo'lsa shu yerda bor
    user = await repo.find_user(raw)
    if user is not None:
        return user.id, user.full_name or (f"@{user.username}" if user.username else str(user.id))

    # So'nggi imkoniyat: Telegram'dan so'rab ko'ramiz. Ochiq kanal/guruh
    # uchun ishlaydi, oddiy foydalanuvchi uchun odatda yo'q — shuning uchun
    # xatoni yutamiz va «topilmadi» deb javob beramiz.
    with contextlib.suppress(Exception):
        chat = await bot.get_chat("@" + raw)
        if chat.type == "private":
            return chat.id, chat.full_name or f"@{raw}"

    return None, raw


@router.message(AdminForm.waiting_admin, F.text)
async def on_admin(message: Message, state: FSMContext, bot: Bot) -> None:
    user_id, name = await _resolve(message.text or "", bot)

    if user_id is None or user_id <= 0:
        await message.answer(T.ADMIN_NOT_FOUND, reply_markup=akb.cancel("adm:admins"))
        return

    await state.clear()

    if not add_admin(user_id):
        await message.answer(T.ADMIN_EXISTS.format(name=html.escape(name)))
        await _view(message)
        return

    await repo.save_extra_admins(ADMIN_IDS - OWNER_IDS)
    # Admin bloklangan bo'lsa, bloki avtomatik olinadi — aks holda
    # panelga kira olsa ham har bir xabari BanMiddleware'da to'xtardi.
    existing = await repo.get_user(user_id)
    if existing is not None and existing.is_banned:
        await repo.set_ban(user_id, False)

    await message.answer(T.ADMIN_ADDED.format(name=html.escape(name), id=user_id))

    # Yangi adminni xabardor qilamiz. Botni bloklagan bo'lsa — jim o'tamiz.
    with contextlib.suppress(Exception):
        await bot.send_message(user_id, T.ADMIN_NOTIFY)

    await _view(message)


@router.message(AdminForm.waiting_admin)
async def on_admin_invalid(message: Message) -> None:
    await message.answer(T.INVALID, reply_markup=akb.cancel("adm:admins"))


# ────────────────────────── adminlikdan olish ───────────────────────

@router.callback_query(F.data.startswith("adm:am:rm:"))
async def cb_remove_ask(callback: CallbackQuery) -> None:
    try:
        user_id = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer()
        return

    if is_owner(user_id):
        await callback.answer("Asosiy adminni olib bo'lmaydi", show_alert=True)
        return
    if user_id == callback.from_user.id:
        await callback.answer("O'zingizni olib tashlay olmaysiz", show_alert=True)
        return

    name = await _name_of(user_id)
    await callback.answer()
    await _reply(
        callback,
        f"🗑 <b>{html.escape(name)}</b> (<code>{user_id}</code>) adminlikdan olib tashlansinmi?",
        akb.admin_confirm_remove(user_id),
    )


@router.callback_query(F.data.startswith("adm:am:rmyes:"))
async def cb_remove(callback: CallbackQuery) -> None:
    try:
        user_id = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer()
        return

    if user_id == callback.from_user.id:
        await callback.answer(T.ADMIN_SELF_REMOVE, show_alert=True)
        return
    if not remove_admin(user_id):
        await callback.answer(T.ADMIN_OWNER_LOCKED.replace("<code>", "").replace("</code>", ""), show_alert=True)
        return

    await repo.save_extra_admins(ADMIN_IDS - OWNER_IDS)
    await callback.answer("🗑 Olib tashlandi")
    await _view(callback)


# ─────────────────────── ishga tushirishda yuklash ──────────────────

async def load_saved_admins() -> int:
    """Bazadagi qo'shimcha adminlarni `ADMIN_IDS` ga qo'shadi.

    Bot har safar ishga tushganda bir marta chaqiriladi — panel orqali
    qo'shilgan adminlar shu tariqa qayta ishga tushgandan keyin ham qoladi.
    """
    saved = await repo.extra_admins()
    added = 0
    for user_id in saved:
        if add_admin(user_id):
            added += 1
    return added
