"""MediaGo — barcha router'lar. Tartib muhim: `smart` eng oxirida."""
from aiogram import Router

from handlers import (
    circle,
    download,
    media_playlist,
    music,
    nickname,
    playlist,
    referral,
    smart,
    start,
)


def setup_routers() -> Router:
    root = Router(name="mediago")
    root.include_router(start.router)
    root.include_router(referral.router)
    root.include_router(download.router)
    root.include_router(music.router)
    root.include_router(playlist.router)
    root.include_router(media_playlist.router)
    root.include_router(circle.router)
    root.include_router(nickname.router)
    root.include_router(smart.router)  # tanilmagan xabarlar uchun — oxirgi
    return root
