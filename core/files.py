"""MediaGo — Telegram fayllari bilan ishlash."""
from __future__ import annotations

import time
import uuid
from pathlib import Path

from aiogram import Bot

from config import DOWNLOAD_DIR


def work_dir() -> Path:
    d = DOWNLOAD_DIR / f"{int(time.time())}_{uuid.uuid4().hex[:8]}"
    d.mkdir(parents=True, exist_ok=True)
    return d


async def save_tg_file(bot: Bot, file_id: str, suffix: str = ".bin") -> Path:
    """Telegram'dagi faylni vaqtinchalik papkaga yuklaydi."""
    dest = work_dir() / f"tg_{uuid.uuid4().hex[:8]}{suffix}"
    await bot.download(file_id, destination=dest)
    return dest
