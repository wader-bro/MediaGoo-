"""MediaGo — bot haqidagi ma'lumot (username), ishga tushganda bir marta olinadi.

Klaviaturalar sinxron funksiyalar bo'lgani uchun ular ichida `await bot.me()`
qilib bo'lmaydi — shu sababli username shu yerda saqlanadi.
"""
from __future__ import annotations

USERNAME: str = ""


def set_username(username: str | None) -> None:
    global USERNAME
    USERNAME = (username or "").lstrip("@")


def group_link() -> str:
    """Botni guruhga qo'shish havolasi. Username hali ma'lum bo'lmasa — bo'sh."""
    return f"https://t.me/{USERNAME}?startgroup=true" if USERNAME else ""
