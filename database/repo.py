"""MediaGo — ma'lumotlar bazasi bilan ishlash (repozitoriylar).

Barcha funksiyalar xatoga chidamli: baza ishlamasa ham bot qulamaydi,
faqat admin imkoniyatlari vaqtincha mavjud bo'lmaydi.
"""
from __future__ import annotations

import contextlib
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Sequence

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from database.base import session_scope
from database.models import (
    Ad,
    AdKind,
    AdMode,
    BroadcastLog,
    Channel,
    DownloadLog,
    ReferralEvent,
    Reward,
    Setting,
    User,
    utcnow,
)

log = logging.getLogger("mediago.repo")

# Baza mavjudligi — init paytida aniqlanadi
DB_READY = False


def set_ready(value: bool) -> None:
    global DB_READY
    DB_READY = value


def safe(default: Any = None):
    """Baza xatosida botni qulatmaydigan dekorator."""
    def wrapper(fn):
        async def inner(*args, **kwargs):
            if not DB_READY:
                return default() if callable(default) else default
            try:
                return await fn(*args, **kwargs)
            except Exception as e:
                log.warning("DB xatosi (%s): %s", fn.__name__, e)
                return default() if callable(default) else default
        inner.__name__ = fn.__name__
        return inner
    return wrapper


# ═══════════════════════════ foydalanuvchilar ═══════════════════════

@safe(default=None)
async def upsert_user(
    user_id: int,
    username: str | None = None,
    full_name: str | None = None,
    lang: str | None = None,
) -> User | None:
    async with session_scope() as s:
        user = await s.get(User, user_id)
        if user is None:
            user = User(id=user_id, username=username, full_name=full_name, lang=lang)
            s.add(user)
        else:
            if username is not None:
                user.username = username
            if full_name is not None:
                user.full_name = full_name
            if lang:
                user.lang = lang
            user.last_seen = utcnow()
        await s.flush()
        return user


@safe(default=None)
async def get_user(user_id: int) -> User | None:
    async with session_scope() as s:
        return await s.get(User, user_id)


@safe(default=False)
async def is_banned(user_id: int) -> bool:
    async with session_scope() as s:
        row = await s.execute(select(User.is_banned).where(User.id == user_id))
        return bool(row.scalar_one_or_none())


@safe(default=False)
async def set_ban(user_id: int, banned: bool, reason: str | None = None) -> bool:
    async with session_scope() as s:
        user = await s.get(User, user_id)
        if user is None:
            user = User(id=user_id)
            s.add(user)
        user.is_banned = banned
        user.ban_reason = reason if banned else None
        user.banned_at = utcnow() if banned else None
        return True


@safe(default=list)
async def banned_users(limit: int = 50) -> Sequence[User]:
    async with session_scope() as s:
        rows = await s.execute(
            select(User).where(User.is_banned.is_(True)).order_by(User.banned_at.desc()).limit(limit)
        )
        return list(rows.scalars())


@safe(default=None)
async def find_user(query: str) -> User | None:
    """ID yoki @username bo'yicha topadi."""
    query = (query or "").strip().lstrip("@")
    async with session_scope() as s:
        if query.isdigit():
            return await s.get(User, int(query))
        rows = await s.execute(
            select(User).where(func.lower(User.username) == query.lower()).limit(1)
        )
        return rows.scalar_one_or_none()


@safe(default=list)
async def users_page(offset: int = 0, limit: int = 10) -> Sequence[User]:
    """Barcha foydalanuvchilar — eng yangi qo'shilgani birinchi."""
    async with session_scope() as s:
        rows = await s.execute(
            select(User).order_by(User.created_at.desc(), User.id.desc())
            .offset(max(0, offset)).limit(limit)
        )
        return list(rows.scalars())


@safe(default=0)
async def users_total() -> int:
    async with session_scope() as s:
        row = await s.execute(select(func.count()).select_from(User))
        return int(row.scalar_one() or 0)


@safe(default=list)
async def all_user_ids(include_banned: bool = False) -> list[int]:
    async with session_scope() as s:
        stmt = select(User.id)
        if not include_banned:
            stmt = stmt.where(User.is_banned.is_(False))
        rows = await s.execute(stmt)
        return [int(r) for r in rows.scalars()]


# ───────────────────────────── statistika ───────────────────────────

@safe(default=dict)
async def stats() -> dict[str, int]:
    now = datetime.now(timezone.utc)
    async with session_scope() as s:
        async def count(stmt) -> int:
            return int((await s.execute(stmt)).scalar_one() or 0)

        total = await count(select(func.count()).select_from(User))
        banned = await count(select(func.count()).select_from(User).where(User.is_banned.is_(True)))
        day = await count(
            select(func.count()).select_from(User).where(User.last_seen >= now - timedelta(days=1))
        )
        week = await count(
            select(func.count()).select_from(User).where(User.last_seen >= now - timedelta(days=7))
        )
        month = await count(
            select(func.count()).select_from(User).where(User.last_seen >= now - timedelta(days=30))
        )
        new_today = await count(
            select(func.count()).select_from(User).where(User.created_at >= now - timedelta(days=1))
        )
        downloads = await count(select(func.coalesce(func.sum(User.downloads), 0)))
        dl_today = await count(
            select(func.count()).select_from(DownloadLog)
            .where(DownloadLog.created_at >= now - timedelta(days=1))
        )
        referred = await count(select(func.count()).select_from(ReferralEvent))

        return {
            "total": total,
            "banned": banned,
            "active_day": day,
            "active_week": week,
            "active_month": month,
            "new_today": new_today,
            "downloads": downloads,
            "downloads_today": dl_today,
            "referrals": referred,
        }


@safe(default=None)
async def log_download(user_id: int, kind: str = "", platform: str | None = None) -> int:
    """Yuklamani qayd etadi va foydalanuvchining reklama hisoblagichini oshiradi.

    Qaytaradi: reklamadan keyingi yuklamalar soni (reklama qoidasi uchun).
    """
    async with session_scope() as s:
        s.add(DownloadLog(user_id=user_id, kind=kind[:32], platform=(platform or "")[:32] or None))
        user = await s.get(User, user_id)
        if user is None:
            user = User(id=user_id)
            s.add(user)
            await s.flush()
        user.downloads = (user.downloads or 0) + 1
        user.ads_counter = (user.ads_counter or 0) + 1
        return user.ads_counter


@safe(default=None)
async def reset_ads_counter(user_id: int) -> None:
    async with session_scope() as s:
        await s.execute(update(User).where(User.id == user_id).values(ads_counter=0))


# ═══════════════════════════ majburiy obuna ═════════════════════════

@safe(default=list)
async def channels(active_only: bool = False) -> Sequence[Channel]:
    async with session_scope() as s:
        stmt = select(Channel).order_by(Channel.position, Channel.id)
        if active_only:
            stmt = stmt.where(Channel.is_active.is_(True))
        rows = await s.execute(stmt)
        return list(rows.scalars())


@safe(default=None)
async def add_channel(
    chat_id: int, username: str | None, title: str, invite_link: str | None = None
) -> Channel | None:
    async with session_scope() as s:
        existing = await s.execute(select(Channel).where(Channel.chat_id == chat_id))
        ch = existing.scalar_one_or_none()
        if ch:
            ch.username, ch.title, ch.invite_link, ch.is_active = username, title, invite_link, True
            return ch
        ch = Channel(chat_id=chat_id, username=username, title=title, invite_link=invite_link)
        s.add(ch)
        await s.flush()
        return ch


@safe(default=False)
async def remove_channel(channel_id: int) -> bool:
    async with session_scope() as s:
        await s.execute(delete(Channel).where(Channel.id == channel_id))
        return True


@safe(default=False)
async def toggle_channel(channel_id: int) -> bool:
    async with session_scope() as s:
        ch = await s.get(Channel, channel_id)
        if ch is None:
            return False
        ch.is_active = not ch.is_active
        return ch.is_active


# ═════════════════════════════ reklamalar ═══════════════════════════

@safe(default=list)
async def ads(active_only: bool = False) -> Sequence[Ad]:
    async with session_scope() as s:
        stmt = select(Ad).order_by(Ad.id.desc())
        if active_only:
            stmt = stmt.where(Ad.is_active.is_(True))
        rows = await s.execute(stmt)
        return list(rows.scalars())


@safe(default=None)
async def get_ad(ad_id: int) -> Ad | None:
    async with session_scope() as s:
        return await s.get(Ad, ad_id)


@safe(default=None)
async def create_ad(
    title: str,
    kind: AdKind = AdKind.text,
    text: str | None = None,
    file_id: str | None = None,
    buttons: list | None = None,
    mode: AdMode = AdMode.every,
    every_n: int = 3,
    chance: int = 25,
) -> Ad | None:
    async with session_scope() as s:
        ad = Ad(
            title=title[:120], kind=kind, text=text, file_id=file_id,
            buttons=buttons or [], mode=mode, every_n=every_n, chance=chance,
        )
        s.add(ad)
        await s.flush()
        return ad


@safe(default=False)
async def update_ad(ad_id: int, **fields: Any) -> bool:
    async with session_scope() as s:
        ad = await s.get(Ad, ad_id)
        if ad is None:
            return False
        for key, value in fields.items():
            if hasattr(ad, key):
                setattr(ad, key, value)
        return True


@safe(default=False)
async def delete_ad(ad_id: int) -> bool:
    async with session_scope() as s:
        await s.execute(delete(Ad).where(Ad.id == ad_id))
        return True


@safe(default=False)
async def toggle_ad(ad_id: int) -> bool:
    async with session_scope() as s:
        ad = await s.get(Ad, ad_id)
        if ad is None:
            return False
        ad.is_active = not ad.is_active
        return ad.is_active


@safe(default=None)
async def bump_ad_views(ad_id: int) -> None:
    async with session_scope() as s:
        await s.execute(update(Ad).where(Ad.id == ad_id).values(views=Ad.views + 1))


# ═════════════════════════════ referallar ═══════════════════════════

@safe(default=False)
async def register_referral(referrer_id: int, invited_id: int) -> bool:
    """Yangi taklifni qayd etadi. Takror yoki o'z-o'ziga bo'lsa — False."""
    if referrer_id == invited_id:
        return False
    async with session_scope() as s:
        invited = await s.get(User, invited_id)
        # allaqachon kimdir taklif qilgan bo'lsa — o'zgartirmaymiz
        if invited is not None and invited.referrer_id:
            return False
        exists = await s.execute(select(ReferralEvent.id).where(ReferralEvent.invited_id == invited_id))
        if exists.scalar_one_or_none():
            return False

        referrer = await s.get(User, referrer_id)
        if referrer is None:
            return False
        if invited is None:
            invited = User(id=invited_id)
            s.add(invited)
            await s.flush()

        invited.referrer_id = referrer_id
        referrer.referral_count = (referrer.referral_count or 0) + 1
        s.add(ReferralEvent(referrer_id=referrer_id, invited_id=invited_id))
        return True


@safe(default=list)
async def leaderboard(limit: int = 10) -> list[tuple[int, str | None, str | None, int]]:
    async with session_scope() as s:
        rows = await s.execute(
            select(User.id, User.username, User.full_name, User.referral_count)
            .where(User.referral_count > 0)
            .order_by(User.referral_count.desc(), User.created_at)
            .limit(limit)
        )
        return [tuple(r) for r in rows.all()]


@safe(default=dict)
async def referral_stats(user_id: int) -> dict[str, Any]:
    async with session_scope() as s:
        user = await s.get(User, user_id)
        count = int(user.referral_count) if user else 0

        rank = 0
        if count:
            higher = await s.execute(
                select(func.count()).select_from(User).where(User.referral_count > count)
            )
            rank = int(higher.scalar_one() or 0) + 1

        recent = await s.execute(
            select(User.id, User.username, User.full_name, ReferralEvent.created_at)
            .join(ReferralEvent, ReferralEvent.invited_id == User.id)
            .where(ReferralEvent.referrer_id == user_id)
            .order_by(ReferralEvent.created_at.desc())
            .limit(10)
        )
        rewards = await s.execute(
            select(Reward).where(Reward.is_active.is_(True)).order_by(Reward.threshold)
        )
        reward_list = list(rewards.scalars())
        nxt = next((r for r in reward_list if r.threshold > count), None)

        return {
            "count": count,
            "rank": rank,
            "recent": [tuple(r) for r in recent.all()],
            "rewards": [(r.threshold, r.title, r.description) for r in reward_list],
            "earned": [(r.threshold, r.title) for r in reward_list if r.threshold <= count],
            "next": (nxt.threshold, nxt.title) if nxt else None,
        }


@safe(default=list)
async def rewards(active_only: bool = False) -> Sequence[Reward]:
    async with session_scope() as s:
        stmt = select(Reward).order_by(Reward.threshold)
        if active_only:
            stmt = stmt.where(Reward.is_active.is_(True))
        rows = await s.execute(stmt)
        return list(rows.scalars())


@safe(default=None)
async def add_reward(threshold: int, title: str, description: str | None = None) -> Reward | None:
    async with session_scope() as s:
        existing = await s.execute(select(Reward).where(Reward.threshold == threshold))
        rw = existing.scalar_one_or_none()
        if rw:
            rw.title, rw.description, rw.is_active = title, description, True
            return rw
        rw = Reward(threshold=threshold, title=title[:120], description=description)
        s.add(rw)
        await s.flush()
        return rw


@safe(default=False)
async def delete_reward(reward_id: int) -> bool:
    async with session_scope() as s:
        await s.execute(delete(Reward).where(Reward.id == reward_id))
        return True


# ═════════════════════════════ sozlamalar ═══════════════════════════

DEFAULT_SETTINGS: dict[str, str] = {
    "force_sub_enabled": "0",
    "ads_enabled": "0",
    "referral_enabled": "1",
    "maintenance": "0",
    "welcome_bonus": "0",
}


@safe(default=None)
async def get_setting(key: str, default: str | None = None) -> str | None:
    async with session_scope() as s:
        row = await s.get(Setting, key)
        if row is not None and row.value is not None:
            return row.value
    return default if default is not None else DEFAULT_SETTINGS.get(key)


async def get_flag(key: str) -> bool:
    value = await get_setting(key)
    if value is None:
        value = DEFAULT_SETTINGS.get(key, "0")
    return str(value).lower() in {"1", "true", "yes", "on"}


@safe(default=False)
async def set_setting(key: str, value: str) -> bool:
    async with session_scope() as s:
        row = await s.get(Setting, key)
        if row is None:
            s.add(Setting(key=key, value=str(value)))
        else:
            row.value = str(value)
        return True


async def toggle_flag(key: str) -> bool:
    new = not await get_flag(key)
    await set_setting(key, "1" if new else "0")
    return new


@safe(default=dict)
async def all_settings() -> dict[str, str]:
    async with session_scope() as s:
        rows = await s.execute(select(Setting))
        data = dict(DEFAULT_SETTINGS)
        for row in rows.scalars():
            data[row.key] = row.value or ""
        return data


# ═════════════════════════════ broadcast ════════════════════════════

@safe(default=None)
async def start_broadcast(admin_id: int, preview: str, total: int) -> int | None:
    async with session_scope() as s:
        row = BroadcastLog(admin_id=admin_id, preview=preview[:255], total=total)
        s.add(row)
        await s.flush()
        return row.id


@safe(default=None)
async def finish_broadcast(log_id: int, sent: int, failed: int, blocked: int) -> None:
    async with session_scope() as s:
        row = await s.get(BroadcastLog, log_id)
        if row is None:
            return
        row.sent, row.failed, row.blocked = sent, failed, blocked
        row.finished_at = utcnow()


@safe(default=list)
async def recent_broadcasts(limit: int = 5) -> Sequence[BroadcastLog]:
    async with session_scope() as s:
        rows = await s.execute(select(BroadcastLog).order_by(BroadcastLog.id.desc()).limit(limit))
        return list(rows.scalars())


# ────────────────────────── xizmat funksiyalari ─────────────────────

async def ping() -> bool:
    """Baza javob beryaptimi?"""
    try:
        async with session_scope() as s:
            await s.execute(select(1))
        return True
    except Exception:
        return False


@contextlib.asynccontextmanager
async def raw_session() -> "AsyncSession":  # type: ignore[misc]
    async with session_scope() as s:
        yield s
