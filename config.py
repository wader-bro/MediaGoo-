"""MediaGo — global konfiguratsiya."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone, tzinfo
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, "") or default)
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, "") or default)
    except ValueError:
        return default


BOT_TOKEN: str = os.getenv("BOT_TOKEN", "").strip()

def _ids(*names: str) -> set[int]:
    out: set[int] = set()
    for name in names:
        for chunk in (os.getenv(name, "") or "").replace(" ", "").split(","):
            chunk = chunk.strip().lstrip("+")
            if chunk.isdigit():
                out.add(int(chunk))
    return out


# ADMINS — eski nom, ADMIN_IDS — yangi nom. Ikkalasi ham qo'llab-quvvatlanadi.
ADMINS: set[int] = _ids("ADMIN_IDS", "ADMINS")
ADMIN_IDS: set[int] = ADMINS

# `.env` dagi adminlar — bular «asosiy» adminlar: panel orqali o'chirib
# bo'lmaydi va bot qayta ishga tushganda ham har doim qoladi.
# Panel orqali qo'shilganlari esa bazada saqlanadi (`extra_admins` sozlamasi).
OWNER_IDS: frozenset[int] = frozenset(ADMINS)


def is_admin(user_id: int | None) -> bool:
    return bool(user_id) and user_id in ADMIN_IDS


def is_owner(user_id: int | None) -> bool:
    """`.env` da yozilgan asosiy admin (paneldan olib tashlab bo'lmaydi)."""
    return bool(user_id) and user_id in OWNER_IDS


# MUHIM: `ADMIN_IDS` ni almashtirmaymiz, faqat ichini o'zgartiramiz —
# boshqa modullar uni `from config import ADMIN_IDS` bilan olib qo'yishgan,
# yangi to'plam yaratilsa ular eskisini ko'rib qolardi.
def add_admin(user_id: int) -> bool:
    """Yangi admin qo'shadi. Allaqachon admin bo'lsa — False."""
    if user_id in ADMIN_IDS:
        return False
    ADMIN_IDS.add(user_id)
    return True


def remove_admin(user_id: int) -> bool:
    """Adminlikni olib tashlaydi. Asosiy admin bo'lsa — False."""
    if user_id in OWNER_IDS or user_id not in ADMIN_IDS:
        return False
    ADMIN_IDS.discard(user_id)
    return True


def extra_admin_ids() -> list[int]:
    """Panel orqali qo'shilgan adminlar (asosiylardan tashqari)."""
    return sorted(ADMIN_IDS - OWNER_IDS)


# Bot yaratuvchisining @username'i — «Bot haqida» bo'limida ko'rsatiladi.
# Bo'sh qoldirilsa, bazadagi birinchi adminning username'i olinadi.
ADMIN_USERNAME: str = (os.getenv("ADMIN_USERNAME") or "").strip().lstrip("@")


def owner_id() -> int:
    """Asosiy admin (bot yaratuvchisi) ID si.

    Faqat `.env` dagilardan olinadi — paneldan qo'shilgan admin
    tasodifan kichikroq ID bilan «egaga» aylanib qolmasligi uchun.
    """
    return next(iter(sorted(OWNER_IDS or ADMIN_IDS)), 0)

DEFAULT_LANG: str = (os.getenv("DEFAULT_LANG") or "uz").strip().lower()

# ── Vaqt mintaqasi ──
# Statistikadagi «bugun» aynan shu mintaqaning yarim tunidan boshlanadi.
# Server Londonda turgani uchun kun O'zbekistondan 5 soat kech boshlanmasin —
# baza esa har doim UTC da saqlanadi, faqat chegaralar shu yerda hisoblanadi.
TIMEZONE: str = (os.getenv("TIMEZONE") or "Asia/Tashkent").strip()

# `zoneinfo` bazasi bo'lmagan tizimlarda (odatda Windows, `tzdata` o'rnatilmasa)
# ham statistika ishlashi kerak — shuning uchun qat'iy zaxira siljish.
_FALLBACK_TZ = timezone(timedelta(hours=5), "UTC+5")


@lru_cache(maxsize=1)
def local_tz() -> tzinfo:
    """Amaldagi vaqt mintaqasi. Topilmasa — UTC+5 zaxirasi."""
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo(TIMEZONE)
    except Exception:
        return _FALLBACK_TZ


def now_local() -> datetime:
    """Mahalliy vaqt (mintaqa bilan)."""
    return datetime.now(local_tz())


def to_local(value: datetime | None) -> datetime | None:
    """Bazadan kelgan vaqtni mahalliy mintaqaga o'giradi.

    SQLite mintaqani saqlamaydi va «yalang'och» (naive) vaqt qaytaradi —
    unday holatda vaqt UTC deb qabul qilinadi (biz shunday yozamiz).
    """
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(local_tz())

# Bot FAYL YUBORISHDA: Bot API chegarasi 50 MB (48 — xavfsiz zaxira bilan).
# Lokal Bot API server bilan 2000 MB gacha ko'tariladi.
MAX_FILE_MB: int = _int("MAX_FILE_MB", 48)
MAX_FILE_BYTES: int = MAX_FILE_MB * 1024 * 1024

# Bot FAYL QABUL QILISHDA (getFile): bulutli Bot API chegarasi atigi 20 MB.
# Lokal Bot API server bilan bu cheklov umuman yo'q.
TG_INCOMING_LIMIT_MB: int = 20

DOWNLOAD_DIR: Path = BASE_DIR / (os.getenv("DOWNLOAD_DIR") or "downloads")
ASSETS_DIR: Path = BASE_DIR / "assets"

# ── Eski SQLite bazasi (mavjud funksiyalar shuni ishlatishda davom etadi) ──
DB_PATH: Path = BASE_DIR / "mediago.db"

# ── Yangi asosiy baza: PostgreSQL (SQLAlchemy Async + Alembic) ──
# Masalan: postgresql+asyncpg://mediago:parol@localhost:5432/mediago
# Bo'sh qoldirilsa — bot ishdan to'xtamasligi uchun avtomatik SQLite (aiosqlite) ga tushadi.
DATABASE_URL: str = (os.getenv("DATABASE_URL") or "").strip()
SQLITE_FALLBACK_URL: str = f"sqlite+aiosqlite:///{(BASE_DIR / 'mediago_admin.db').as_posix()}"
DB_ECHO: bool = (os.getenv("DB_ECHO") or "").lower() in {"1", "true", "yes"}


def db_url() -> str:
    """Amaldagi baza manzili. PostgreSQL ko'rsatilmagan bo'lsa — SQLite zaxirasi."""
    return DATABASE_URL or SQLITE_FALLBACK_URL


def uses_postgres() -> bool:
    return db_url().startswith("postgresql")

FFMPEG: str = os.getenv("FFMPEG") or "ffmpeg"
FFPROBE: str = os.getenv("FFPROBE") or "ffprobe"

# ── Cookies (YouTube / Instagram «bot emasligini tasdiqlang» to'sig'i uchun) ──
# Nisbiy yo'l loyiha papkasidan hisoblanadi — shu sababli `COOKIES_FILE=cookies.txt`
# Windowsda ham, serverda ham bir xil ishlaydi.
def _cookies_path() -> Path | None:
    raw = (os.getenv("COOKIES_FILE") or "").strip().strip('"').strip("'")
    if not raw:
        return None
    path = Path(raw).expanduser()
    return path if path.is_absolute() else BASE_DIR / path


COOKIES_PATH: Path | None = _cookies_path()
COOKIES_FILE: str = str(COOKIES_PATH) if COOKIES_PATH else ""

# Lokal Bot API server (ixtiyoriy) — 50 MB o'rniga 2000 MB gacha fayl yuborish imkonini beradi
# Masalan: http://127.0.0.1:8081
LOCAL_API_URL: str = (os.getenv("LOCAL_API_URL") or "").strip().rstrip("/")

# Foydalanuvchidan qabul qilinadigan fayl chegarasi.
# Lokal server bo'lsa — yuborish chegarasi bilan bir xil, aks holda 20 MB.
INCOMING_LIMIT_MB: int = MAX_FILE_MB if LOCAL_API_URL else TG_INCOMING_LIMIT_MB
INCOMING_LIMIT_BYTES: int = INCOMING_LIMIT_MB * 1024 * 1024

CIRCLE_MAX_SEC: int = min(_int("CIRCLE_MAX_SEC", 60), 60)
CIRCLE_SIZE: int = 512  # Telegram video note — kvadrat 512x512

RATE_LIMIT_SEC: float = _float("RATE_LIMIT_SEC", 0.8)

# Telegram "message effect" ID lari (faqat shaxsiy chatlarda ishlaydi)
EFFECTS = {
    "fire": "5104841245755180586",      # 🔥
    "like": "5107584321108051014",      # 👍
    "heart": "5159385139981059251",     # ❤️
    "party": "5046509860389126442",     # 🎉
    "poop": "5046589136895476101",      # 💩
    "dislike": "5104858069142078462",   # 👎
}

DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
