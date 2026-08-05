"""MediaGo — admin panel modellari.

MUHIM: barcha jadval nomlari `mg_` prefiksi bilan — eski SQLite bazasidagi
`users` va `stats` jadvallariga hech qanday ta'sir qilmaydi.
"""
from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow,
        server_default=func.now(), nullable=False,
    )


# ──────────────────────────── foydalanuvchilar ──────────────────────

class User(TimestampMixin, Base):
    __tablename__ = "mg_users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    username: Mapped[str | None] = mapped_column(String(64))
    full_name: Mapped[str | None] = mapped_column(String(255))
    lang: Mapped[str | None] = mapped_column(String(8))

    is_banned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ban_reason: Mapped[str | None] = mapped_column(String(500))
    banned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    is_subscribed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    downloads: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # reklama ko'rsatish hisoblagichi (oxirgi reklamadan keyingi yuklamalar soni)
    ads_counter: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    referrer_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("mg_users.id", ondelete="SET NULL"), index=True
    )
    referral_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reward_level: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )

    referrer = relationship("User", remote_side=[id], backref="invited")

    __table_args__ = (
        Index("ix_mg_users_last_seen", "last_seen"),
        Index("ix_mg_users_referral_count", "referral_count"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User {self.id} @{self.username}>"


# ─────────────────────────── majburiy obuna ─────────────────────────

class Channel(TimestampMixin, Base):
    """Majburiy obuna kanali."""
    __tablename__ = "mg_channels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    username: Mapped[str | None] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(255), default="")
    invite_link: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    __table_args__ = (UniqueConstraint("chat_id", name="uq_mg_channels_chat_id"),)

    @property
    def link(self) -> str:
        if self.invite_link:
            return self.invite_link
        if self.username:
            return f"https://t.me/{self.username.lstrip('@')}"
        return ""

    @property
    def label(self) -> str:
        return self.title or (f"@{self.username}" if self.username else str(self.chat_id))


# ───────────────────────────── reklamalar ───────────────────────────

class AdKind(str, enum.Enum):
    text = "text"
    photo = "photo"
    video = "video"
    animation = "animation"
    link = "link"        # URL reklamasi — Telegram havola ko'rinishini (preview) chiqaradi


class AdMode(str, enum.Enum):
    every = "every"      # har X yuklamadan keyin
    random = "random"    # tasodifiy (foiz bilan)


class Ad(TimestampMixin, Base):
    __tablename__ = "mg_ads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120), default="")
    kind: Mapped[AdKind] = mapped_column(
        Enum(AdKind, name="mg_ad_kind", native_enum=False, length=16),
        default=AdKind.text, nullable=False,
    )
    text: Mapped[str | None] = mapped_column(Text)
    file_id: Mapped[str | None] = mapped_column(String(255))
    # [[{"text": "Bosing", "url": "https://…"}], …]
    buttons: Mapped[list | None] = mapped_column(JSON, default=list)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    mode: Mapped[AdMode] = mapped_column(
        Enum(AdMode, name="mg_ad_mode", native_enum=False, length=16),
        default=AdMode.every, nullable=False,
    )
    every_n: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    chance: Mapped[int] = mapped_column(Integer, default=25, nullable=False)   # foiz
    views: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Ad {self.id} {self.title!r}>"


# ────────────────────────── referal mukofotlari ─────────────────────

class Reward(TimestampMixin, Base):
    __tablename__ = "mg_rewards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    threshold: Mapped[int] = mapped_column(Integer, nullable=False)   # nechta taklif uchun
    title: Mapped[str] = mapped_column(String(120), default="")
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("threshold", name="uq_mg_rewards_threshold"),)


class ReferralEvent(Base):
    """Kim kimni taklif qilgani — statistika va tekshiruv uchun."""
    __tablename__ = "mg_referrals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    referrer_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    invited_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )

    __table_args__ = (UniqueConstraint("invited_id", name="uq_mg_referrals_invited"),)


# ─────────────────────────── sozlamalar / loglar ────────────────────

class Setting(TimestampMixin, Base):
    __tablename__ = "mg_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str | None] = mapped_column(Text)


class BroadcastLog(Base):
    __tablename__ = "mg_broadcasts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    admin_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    preview: Mapped[str | None] = mapped_column(String(255))
    total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    blocked: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DownloadLog(Base):
    """Yuklamalar statistikasi (kunlik grafiklar uchun)."""
    __tablename__ = "mg_downloads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    platform: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False, index=True
    )
