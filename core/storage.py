"""MediaGo — SQLite saqlash: foydalanuvchilar, til, statistika + callback token'lari."""
from __future__ import annotations

import asyncio
import secrets
import sqlite3
import threading
import time
from typing import Any

from config import DB_PATH, DEFAULT_LANG

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None

# Callback tugmalari uchun qisqa token -> payload (callback_data 64 bayt bilan cheklangan)
_TOKENS: dict[str, dict[str, Any]] = {}
_TOKEN_TTL = 60 * 60 * 6  # 6 soat
_TOKEN_MAX = 5000


def _db() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
    return _conn


def init() -> None:
    with _lock:
        db = _db()
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id    INTEGER PRIMARY KEY,
                username   TEXT,
                full_name  TEXT,
                lang       TEXT,
                created_at INTEGER,
                last_seen  INTEGER
            );
            CREATE TABLE IF NOT EXISTS stats (
                key   TEXT PRIMARY KEY,
                value INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS playlist (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL,
                title      TEXT NOT NULL,
                artist     TEXT NOT NULL DEFAULT '',
                url        TEXT,
                query      TEXT,
                -- millisekundda: bir soniya ichida qo'shilgan qo'shiqlar ham
                -- to'g'ri tartibda turishi uchun
                created_at INTEGER NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS ux_playlist_track
                ON playlist (user_id, title, artist);
            CREATE INDEX IF NOT EXISTS ix_playlist_user ON playlist (user_id, id);

            -- Media playlist: havoladan yuklangan videolar («Media yuklash» bo'limi)
            CREATE TABLE IF NOT EXISTS media_playlist (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL,
                title      TEXT NOT NULL,
                url        TEXT NOT NULL,
                platform   TEXT NOT NULL DEFAULT '',
                icon       TEXT NOT NULL DEFAULT '',
                created_at INTEGER NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS ux_media_playlist_url
                ON media_playlist (user_id, url);
            CREATE INDEX IF NOT EXISTS ix_media_playlist_user
                ON media_playlist (user_id, id);

            -- Telegram file_id keshi: bir marta yuklangan media qayta
            -- so'ralganda darhol (yuklab o'tirmasdan) yuboriladi.
            CREATE TABLE IF NOT EXISTS file_cache (
                key        TEXT PRIMARY KEY,
                file_id    TEXT NOT NULL,
                kind       TEXT NOT NULL DEFAULT '',
                duration   INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL
            );
            """
        )
        db.commit()


# ────────────────────────────── users ──────────────────────────────

def touch_user(user_id: int, username: str | None, full_name: str | None) -> bool:
    """Foydalanuvchini saqlaydi/yangilaydi. Yangi bo'lsa True qaytaradi."""
    now = int(time.time())
    with _lock:
        db = _db()
        row = db.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,)).fetchone()
        if row is None:
            db.execute(
                "INSERT INTO users (user_id, username, full_name, lang, created_at, last_seen)"
                " VALUES (?,?,?,?,?,?)",
                (user_id, username, full_name, None, now, now),
            )
            db.commit()
            return True
        db.execute(
            "UPDATE users SET username=?, full_name=?, last_seen=? WHERE user_id=?",
            (username, full_name, now, user_id),
        )
        db.commit()
        return False


def username_of(user_id: int) -> str:
    """Foydalanuvchining @username'i (bo'lmasa — bo'sh satr).

    «Bot haqida» bo'limida yaratuvchining username'ini ko'rsatish uchun kerak.
    """
    if not user_id:
        return ""
    with _lock:
        row = _db().execute("SELECT username FROM users WHERE user_id=?", (user_id,)).fetchone()
    return (row["username"] or "").lstrip("@") if row else ""


def get_lang(user_id: int) -> str | None:
    with _lock:
        row = _db().execute("SELECT lang FROM users WHERE user_id=?", (user_id,)).fetchone()
    return row["lang"] if row and row["lang"] else None


def set_lang(user_id: int, lang: str) -> None:
    now = int(time.time())
    with _lock:
        db = _db()
        db.execute(
            "INSERT INTO users (user_id, lang, created_at, last_seen) VALUES (?,?,?,?)"
            " ON CONFLICT(user_id) DO UPDATE SET lang=excluded.lang, last_seen=excluded.last_seen",
            (user_id, lang, now, now),
        )
        db.commit()


def lang_or_default(user_id: int) -> str:
    return get_lang(user_id) or DEFAULT_LANG


# ────────────────────────────── stats ──────────────────────────────

def bump(key: str, amount: int = 1) -> None:
    with _lock:
        db = _db()
        db.execute(
            "INSERT INTO stats (key, value) VALUES (?,?)"
            " ON CONFLICT(key) DO UPDATE SET value = value + excluded.value",
            (key, amount),
        )
        db.commit()


def get_stat(key: str) -> int:
    with _lock:
        row = _db().execute("SELECT value FROM stats WHERE key=?", (key,)).fetchone()
    return int(row["value"]) if row else 0


def users_count() -> int:
    with _lock:
        row = _db().execute("SELECT COUNT(*) AS c FROM users").fetchone()
    return int(row["c"]) if row else 0


# ───────────────────────────── playlist ─────────────────────────────
# Foydalanuvchi yuklab olgan qo'shiqlar shu yerga to'planib boradi.

PLAYLIST_MAX = 100  # bittа foydalanuvchi uchun saqlanadigan maksimal qo'shiq


def playlist_add(
    user_id: int,
    title: str,
    artist: str = "",
    url: str | None = None,
    query: str | None = None,
) -> bool:
    """Qo'shiqni playlistga qo'shadi. Yangi qo'shilgan bo'lsa True.

    Bir xil qo'shiq takror qo'shilmaydi — o'sha yozuv eng yuqoriga ko'tariladi.
    Ro'yxat PLAYLIST_MAX dan oshsa, eng eskilari o'chiriladi.
    """
    title = (title or "").strip()[:120]
    if not title:
        return False
    artist = (artist or "").strip()[:80]
    now = int(time.time() * 1000)

    with _lock:
        db = _db()
        row = db.execute(
            "SELECT id FROM playlist WHERE user_id=? AND title=? AND artist=?",
            (user_id, title, artist),
        ).fetchone()
        if row:
            # takror: havolani yangilaymiz va yuqoriga ko'taramiz
            db.execute(
                "UPDATE playlist SET url=COALESCE(?, url), query=COALESCE(?, query),"
                " created_at=? WHERE id=?",
                (url, query, now, row["id"]),
            )
            db.commit()
            return False

        db.execute(
            "INSERT INTO playlist (user_id, title, artist, url, query, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (user_id, title, artist, url, query, now),
        )
        db.execute(
            "DELETE FROM playlist WHERE user_id=? AND id NOT IN ("
            "  SELECT id FROM playlist WHERE user_id=? ORDER BY created_at DESC, id DESC LIMIT ?"
            ")",
            (user_id, user_id, PLAYLIST_MAX),
        )
        db.commit()
        return True


def playlist_items(user_id: int, limit: int = PLAYLIST_MAX) -> list[dict[str, Any]]:
    """Playlist — eng yangisi birinchi."""
    with _lock:
        rows = _db().execute(
            "SELECT id, title, artist, url, query FROM playlist WHERE user_id=?"
            " ORDER BY created_at DESC, id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def playlist_get(user_id: int, item_id: int) -> dict[str, Any] | None:
    with _lock:
        row = _db().execute(
            "SELECT id, title, artist, url, query FROM playlist WHERE user_id=? AND id=?",
            (user_id, item_id),
        ).fetchone()
    return dict(row) if row else None


def playlist_remove(user_id: int, item_id: int) -> bool:
    with _lock:
        db = _db()
        cur = db.execute("DELETE FROM playlist WHERE user_id=? AND id=?", (user_id, item_id))
        db.commit()
    return cur.rowcount > 0


def playlist_clear(user_id: int) -> int:
    with _lock:
        db = _db()
        cur = db.execute("DELETE FROM playlist WHERE user_id=?", (user_id,))
        db.commit()
    return cur.rowcount


def playlist_remove_many(user_id: int, ids: list[int] | set[int]) -> int:
    """Bir nechta qo'shiqni birdaniga o'chiradi (belgilab o'chirish uchun)."""
    ids = [int(i) for i in ids]
    if not ids:
        return 0
    marks = ",".join("?" * len(ids))
    with _lock:
        db = _db()
        cur = db.execute(
            f"DELETE FROM playlist WHERE user_id=? AND id IN ({marks})", (user_id, *ids)
        )
        db.commit()
    return cur.rowcount


def playlist_count(user_id: int) -> int:
    with _lock:
        row = _db().execute(
            "SELECT COUNT(*) AS c FROM playlist WHERE user_id=?", (user_id,)
        ).fetchone()
    return int(row["c"]) if row else 0


# ─────────────────────────── media playlist ─────────────────────────
# «Media yuklash» bo'limida saqlangan havolalar: video/rasm/audio —
# hammasini keyinchalik bitta bosishda qayta yuklab olish mumkin.

MEDIA_MAX = 100


def media_add(
    user_id: int,
    title: str,
    url: str,
    platform: str = "",
    icon: str = "",
) -> bool:
    """Havolani media playlistga qo'shadi. Yangi qo'shilgan bo'lsa True."""
    url = (url or "").strip()
    if not url:
        return False
    title = ((title or "").strip() or url)[:160]
    now = int(time.time() * 1000)

    with _lock:
        db = _db()
        row = db.execute(
            "SELECT id FROM media_playlist WHERE user_id=? AND url=?", (user_id, url)
        ).fetchone()
        if row:
            # takror: yozuvni yangilab, ro'yxat boshiga ko'taramiz
            db.execute(
                "UPDATE media_playlist SET title=?, platform=?, icon=?, created_at=? WHERE id=?",
                (title, platform, icon, now, row["id"]),
            )
            db.commit()
            return False

        db.execute(
            "INSERT INTO media_playlist (user_id, title, url, platform, icon, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (user_id, title, url, platform, icon, now),
        )
        db.execute(
            "DELETE FROM media_playlist WHERE user_id=? AND id NOT IN ("
            "  SELECT id FROM media_playlist WHERE user_id=?"
            "  ORDER BY created_at DESC, id DESC LIMIT ?"
            ")",
            (user_id, user_id, MEDIA_MAX),
        )
        db.commit()
        return True


def media_items(user_id: int, limit: int = MEDIA_MAX) -> list[dict[str, Any]]:
    with _lock:
        rows = _db().execute(
            "SELECT id, title, url, platform, icon FROM media_playlist WHERE user_id=?"
            " ORDER BY created_at DESC, id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def media_get(user_id: int, item_id: int) -> dict[str, Any] | None:
    with _lock:
        row = _db().execute(
            "SELECT id, title, url, platform, icon FROM media_playlist WHERE user_id=? AND id=?",
            (user_id, item_id),
        ).fetchone()
    return dict(row) if row else None


def media_remove(user_id: int, item_id: int) -> bool:
    with _lock:
        db = _db()
        cur = db.execute("DELETE FROM media_playlist WHERE user_id=? AND id=?", (user_id, item_id))
        db.commit()
    return cur.rowcount > 0


def media_clear(user_id: int) -> int:
    with _lock:
        db = _db()
        cur = db.execute("DELETE FROM media_playlist WHERE user_id=?", (user_id,))
        db.commit()
    return cur.rowcount


def media_remove_many(user_id: int, ids: list[int] | set[int]) -> int:
    """Bir nechta mediani birdaniga o'chiradi."""
    ids = [int(i) for i in ids]
    if not ids:
        return 0
    marks = ",".join("?" * len(ids))
    with _lock:
        db = _db()
        cur = db.execute(
            f"DELETE FROM media_playlist WHERE user_id=? AND id IN ({marks})", (user_id, *ids)
        )
        db.commit()
    return cur.rowcount


def media_count(user_id: int) -> int:
    with _lock:
        row = _db().execute(
            "SELECT COUNT(*) AS c FROM media_playlist WHERE user_id=?", (user_id,)
        ).fetchone()
    return int(row["c"]) if row else 0


# ───────────────────────── Telegram file keshi ──────────────────────
# Bir marta yuborilgan fayl Telegram serverida qoladi va uni `file_id`
# bo'yicha qayta yuborish mumkin — bu yuklab olish va yuklashni butunlay
# chetlab o'tadi, ya'ni javob bir necha soniya o'rniga bir zumda keladi.

FILE_CACHE_TTL = 60 * 60 * 24 * 60  # 60 kun


def cached_media(key: str) -> dict[str, Any] | None:
    """Kesh yozuvi: {"file_id": …, "duration": …} yoki None."""
    if not key:
        return None
    with _lock:
        row = _db().execute(
            "SELECT file_id, duration, created_at FROM file_cache WHERE key=?", (key,)
        ).fetchone()
    if not row:
        return None
    if int(time.time()) - int(row["created_at"]) > FILE_CACHE_TTL:
        drop_cached_media(key)
        return None
    return {"file_id": row["file_id"], "duration": int(row["duration"] or 0)}


def cache_media(key: str, file_id: str, kind: str = "", duration: int = 0) -> None:
    if not key or not file_id:
        return
    with _lock:
        db = _db()
        db.execute(
            "INSERT INTO file_cache (key, file_id, kind, duration, created_at) VALUES (?,?,?,?,?)"
            " ON CONFLICT(key) DO UPDATE SET file_id=excluded.file_id,"
            " duration=excluded.duration, created_at=excluded.created_at",
            (key, file_id, kind, int(duration or 0), int(time.time())),
        )
        db.commit()


def drop_cached_media(key: str) -> None:
    """Telegram file_id ni qabul qilmasa — yozuvni olib tashlaymiz."""
    with _lock:
        db = _db()
        db.execute("DELETE FROM file_cache WHERE key=?", (key,))
        db.commit()


# ────────────────────────── callback tokenlari ──────────────────────

def put_token(payload: dict[str, Any]) -> str:
    """Payload'ni saqlab, qisqa token qaytaradi (callback_data uchun)."""
    _gc_tokens()
    token = secrets.token_urlsafe(6)
    _TOKENS[token] = {"_ts": time.time(), **payload}
    return token


def get_token(token: str) -> dict[str, Any] | None:
    data = _TOKENS.get(token)
    if not data:
        return None
    if time.time() - data["_ts"] > _TOKEN_TTL:
        _TOKENS.pop(token, None)
        return None
    return data


def update_token(token: str, **fields: Any) -> None:
    if token in _TOKENS:
        _TOKENS[token].update(fields)


def _gc_tokens() -> None:
    if len(_TOKENS) < _TOKEN_MAX:
        return
    now = time.time()
    stale = [k for k, v in _TOKENS.items() if now - v["_ts"] > _TOKEN_TTL]
    for k in stale:
        _TOKENS.pop(k, None)
    if len(_TOKENS) >= _TOKEN_MAX:  # baribir to'la bo'lsa — eng eskilarini olib tashlaymiz
        for k, _ in sorted(_TOKENS.items(), key=lambda kv: kv[1]["_ts"])[: _TOKEN_MAX // 4]:
            _TOKENS.pop(k, None)


# ────────────────────────── async yordamchilar ──────────────────────

async def a(fn, /, *args, **kwargs):
    """Bloklovchi DB chaqiruvini thread'da bajaradi."""
    return await asyncio.to_thread(fn, *args, **kwargs)
