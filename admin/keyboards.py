"""MediaGo — admin panel klaviaturalari."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.models import Ad, Channel, Reward


def _mark(active: bool) -> str:
    return "🟢" if active else "🔴"


# ────────────────────────────── asosiy ──────────────────────────────

def panel() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Statistika", callback_data="adm:stats"),
                InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="adm:users"),
            ],
            [
                InlineKeyboardButton(text="📢 Majburiy obuna", callback_data="adm:channels"),
                InlineKeyboardButton(text="📣 Reklama", callback_data="adm:ads"),
            ],
            [
                InlineKeyboardButton(text="🔗 Referal", callback_data="adm:refs"),
                InlineKeyboardButton(text="📨 Ommaviy xabar", callback_data="adm:cast"),
            ],
            [
                InlineKeyboardButton(text="🛡 Adminlar", callback_data="adm:admins"),
                InlineKeyboardButton(text="⚙️ Sozlamalar", callback_data="adm:settings"),
            ],
            [
                InlineKeyboardButton(text="🔄 Yangilash", callback_data="adm:home"),
                InlineKeyboardButton(text="✖️ Yopish", callback_data="adm:close"),
            ],
        ]
    )


def back(target: str = "adm:home") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="◀️ Orqaga", callback_data=target)]]
    )


def cancel(target: str = "adm:home") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✖️ Bekor qilish", callback_data=target)]]
    )


def refresh(section: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔄 Yangilash", callback_data=f"adm:{section}"),
                InlineKeyboardButton(text="◀️ Orqaga", callback_data="adm:home"),
            ]
        ]
    )


# ─────────────────────────── majburiy obuna ─────────────────────────

def channels(items: list[Channel], enabled: bool) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(
            text=f"{_mark(enabled)} Majburiy obuna: {'yoqilgan' if enabled else 'o‘chiq'}",
            callback_data="adm:ch:toggle_all",
        )
    )
    for ch in items:
        b.row(
            InlineKeyboardButton(text=f"{_mark(ch.is_active)} {ch.label[:28]}",
                                 callback_data=f"adm:ch:tg:{ch.id}"),
            InlineKeyboardButton(text="🗑", callback_data=f"adm:ch:rm:{ch.id}"),
        )
    b.row(InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="adm:ch:add"))
    b.row(
        InlineKeyboardButton(text="🔄 Yangilash", callback_data="adm:channels"),
        InlineKeyboardButton(text="◀️ Orqaga", callback_data="adm:home"),
    )
    return b.as_markup()


# ───────────────────────────── reklamalar ───────────────────────────

def ads(items: list[Ad], enabled: bool) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(
            text=f"{_mark(enabled)} Reklama: {'yoqilgan' if enabled else 'o‘chiq'}",
            callback_data="adm:ad:toggle_all",
        )
    )
    for ad in items:
        b.row(
            InlineKeyboardButton(text=f"{_mark(ad.is_active)} {(ad.title or '—')[:30]}",
                                 callback_data=f"adm:ad:open:{ad.id}")
        )
    b.row(InlineKeyboardButton(text="➕ Reklama yaratish", callback_data="adm:ad:new"))
    b.row(
        InlineKeyboardButton(text="🔄 Yangilash", callback_data="adm:ads"),
        InlineKeyboardButton(text="◀️ Orqaga", callback_data="adm:home"),
    )
    return b.as_markup()


def ad_card(ad: Ad) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔴 O'chirish" if ad.is_active else "🟢 Yoqish",
                    callback_data=f"adm:ad:tg:{ad.id}",
                ),
                InlineKeyboardButton(text="👁 Ko'rish", callback_data=f"adm:ad:preview:{ad.id}"),
            ],
            [
                InlineKeyboardButton(text="✏️ Mazmunni o'zgartirish", callback_data=f"adm:ad:edit:{ad.id}"),
                InlineKeyboardButton(text="⚙️ Qoida", callback_data=f"adm:ad:rule:{ad.id}"),
            ],
            [InlineKeyboardButton(text="🗑 O'chirib tashlash", callback_data=f"adm:ad:del:{ad.id}")],
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data="adm:ads")],
        ]
    )


def ad_rule(ad_id: int | str = "new") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔢 Har N yuklamada", callback_data=f"adm:ad:mode:{ad_id}:every")],
            [InlineKeyboardButton(text="🎲 Tasodifiy", callback_data=f"adm:ad:mode:{ad_id}:random")],
            [InlineKeyboardButton(text="✖️ Bekor qilish", callback_data="adm:ads")],
        ]
    )


def skip_buttons() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⏭ O'tkazib yuborish", callback_data="adm:ad:nobuttons")],
            [InlineKeyboardButton(text="✖️ Bekor qilish", callback_data="adm:ads")],
        ]
    )


def confirm_delete(ad_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🗑 Ha, o'chirilsin", callback_data=f"adm:ad:delyes:{ad_id}"),
                InlineKeyboardButton(text="◀️ Yo'q", callback_data=f"adm:ad:open:{ad_id}"),
            ]
        ]
    )


# ────────────────────────────── referal ─────────────────────────────

def referrals(items: list[Reward], enabled: bool) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(
            text=f"{_mark(enabled)} Referal: {'yoqilgan' if enabled else 'o‘chiq'}",
            callback_data="adm:rf:toggle_all",
        )
    )
    for rw in items:
        b.row(
            InlineKeyboardButton(text=f"{_mark(rw.is_active)} {rw.threshold} → {rw.title[:22]}",
                                 callback_data=f"adm:rf:noop"),
            InlineKeyboardButton(text="🗑", callback_data=f"adm:rf:rm:{rw.id}"),
        )
    b.row(InlineKeyboardButton(text="🎁 Mukofot qo'shish", callback_data="adm:rf:add"))
    b.row(
        InlineKeyboardButton(text="🔄 Yangilash", callback_data="adm:refs"),
        InlineKeyboardButton(text="◀️ Orqaga", callback_data="adm:home"),
    )
    return b.as_markup()


# ───────────────────────────── broadcast ────────────────────────────

def broadcast_confirm() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🚀 Yuborish", callback_data="adm:cast:go"),
                InlineKeyboardButton(text="✖️ Bekor", callback_data="adm:home"),
            ]
        ]
    )


# ─────────────────────────── foydalanuvchilar ───────────────────────

def users() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📋 Barcha foydalanuvchilar", callback_data="adm:us:list:0")],
            [
                InlineKeyboardButton(text="🔍 Topish", callback_data="adm:us:find"),
                InlineKeyboardButton(text="🚫 Bloklash", callback_data="adm:us:ban"),
            ],
            [
                InlineKeyboardButton(text="✅ Blokdan chiqarish", callback_data="adm:us:unban"),
                InlineKeyboardButton(text="🔄 Yangilash", callback_data="adm:users"),
            ],
            [InlineKeyboardButton(text="◀️ Orqaga", callback_data="adm:home")],
        ]
    )


USERS_PER_PAGE = 8


def user_list(items: list, page: int, pages: int) -> InlineKeyboardMarkup:
    """Foydalanuvchilar ro'yxati — har biri bosilsa kartasi ochiladi."""
    b = InlineKeyboardBuilder()
    for user in items:
        name = user.full_name or (f"@{user.username}" if user.username else str(user.id))
        b.row(
            InlineKeyboardButton(
                text=f"{'🚫' if user.is_banned else '👤'} {name[:30]} · {user.id}",
                callback_data=f"adm:us:open:{user.id}",
            )
        )

    if pages > 1:
        b.row(
            InlineKeyboardButton(
                text="◀️", callback_data=f"adm:us:list:{page - 1}" if page > 0 else "adm:us:noop"
            ),
            InlineKeyboardButton(text=f"{page + 1}/{pages}", callback_data="adm:us:noop"),
            InlineKeyboardButton(
                text="▶️",
                callback_data=f"adm:us:list:{page + 1}" if page < pages - 1 else "adm:us:noop",
            ),
        )

    b.row(
        InlineKeyboardButton(text="🔄 Yangilash", callback_data=f"adm:us:list:{page}"),
        InlineKeyboardButton(text="◀️ Orqaga", callback_data="adm:users"),
    )
    return b.as_markup()


def user_card(user_id: int, banned: bool) -> InlineKeyboardMarkup:
    action = (
        InlineKeyboardButton(text="✅ Blokdan chiqarish", callback_data=f"adm:us:unban_id:{user_id}")
        if banned
        else InlineKeyboardButton(text="🚫 Bloklash", callback_data=f"adm:us:ban_id:{user_id}")
    )
    return InlineKeyboardMarkup(
        inline_keyboard=[[action], [InlineKeyboardButton(text="◀️ Orqaga", callback_data="adm:users")]]
    )


# ────────────────────────────── adminlar ────────────────────────────

def admins(items: list[dict]) -> InlineKeyboardMarkup:
    """Adminlar ro'yxati. Asosiy (`.env`) adminda 🗑 tugmasi bo'lmaydi."""
    b = InlineKeyboardBuilder()
    for item in items:
        label = f"{'👑' if item['owner'] else '🛡'} {item['name'][:26]} · {item['id']}"
        if item["owner"]:
            b.row(InlineKeyboardButton(text=label, callback_data="adm:am:noop"))
        else:
            b.row(
                InlineKeyboardButton(text=label, callback_data="adm:am:noop"),
                InlineKeyboardButton(text="🗑", callback_data=f"adm:am:rm:{item['id']}"),
            )
    b.row(InlineKeyboardButton(text="➕ Admin qo'shish", callback_data="adm:am:add"))
    b.row(
        InlineKeyboardButton(text="🔄 Yangilash", callback_data="adm:admins"),
        InlineKeyboardButton(text="◀️ Orqaga", callback_data="adm:home"),
    )
    return b.as_markup()


def admin_confirm_remove(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🗑 Ha, olib tashlansin", callback_data=f"adm:am:rmyes:{user_id}"),
                InlineKeyboardButton(text="◀️ Yo'q", callback_data="adm:admins"),
            ]
        ]
    )


# ───────────────────────────── sozlamalar ───────────────────────────

def settings(flags: dict[str, bool]) -> InlineKeyboardMarkup:
    def row(key: str, label: str) -> list[InlineKeyboardButton]:
        return [
            InlineKeyboardButton(
                text=f"{_mark(flags.get(key, False))} {label}",
                callback_data=f"adm:set:{key}",
            )
        ]

    return InlineKeyboardMarkup(
        inline_keyboard=[
            row("force_sub_enabled", "Majburiy obuna"),
            row("ads_enabled", "Reklama"),
            row("referral_enabled", "Referal tizimi"),
            row("maintenance", "Texnik ish rejimi"),
            [
                InlineKeyboardButton(text="🔄 Yangilash", callback_data="adm:settings"),
                InlineKeyboardButton(text="◀️ Orqaga", callback_data="adm:home"),
            ],
        ]
    )
