"""MediaGo — animatsiyalar va vizual effektlar.

Bu modul botga "tirik" ko'rinish beradi:
  • Loader        — xabarni jonli kadrlar bilan yangilab turadi
  • progress_bar  — ▰▰▰▱▱▱ ko'rinishidagi foiz chizig'i
  • typing        — chat action (yozmoqda / yubormoqda…)
  • effect_id     — Telegram xabar effektlari (🔥 🎉 ❤️ …)
"""
from __future__ import annotations

import asyncio
import contextlib
import random
from typing import Iterable

from aiogram import Bot
from aiogram.enums import ChatAction
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message

from config import EFFECTS

# ────────────────────────── kadrlar to'plami ──────────────────────────

SPINNER = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")
MOON = ("🌑", "🌒", "🌓", "🌔", "🌕", "🌖", "🌗", "🌘")
CLOCK = ("🕐", "🕑", "🕒", "🕓", "🕔", "🕕", "🕖", "🕗", "🕘", "🕙", "🕚", "🕛")
DOTS = ("⬜️⬜️⬜️", "🟦⬜️⬜️", "🟦🟦⬜️", "🟦🟦🟦", "🟦🟦⬜️", "🟦⬜️⬜️")
WAVE = ("▁▂▃", "▂▃▄", "▃▄▅", "▄▅▆", "▅▆▇", "▆▇█", "▇█▇", "█▇▆", "▇▆▅", "▆▅▄", "▅▄▃", "▄▃▂")
MUSIC = ("🎵", "🎶", "🎼", "🎧", "🎤", "🎸")
DOWNLOAD = ("⬇️", "📥", "⬇️", "📦")
CIRCLE = ("◐", "◓", "◑", "◒")
SPARK = ("✨", "💫", "⭐️", "🌟", "✨")
HEART = ("🤍", "💙", "💜", "💗", "❤️")

FRAME_SETS = {
    "spinner": SPINNER,
    "moon": MOON,
    "clock": CLOCK,
    "dots": DOTS,
    "wave": WAVE,
    "music": MUSIC,
    "download": DOWNLOAD,
    "circle": CIRCLE,
    "spark": SPARK,
    "heart": HEART,
}


def progress_bar(percent: float, width: int = 12) -> str:
    """▰▰▰▰▱▱▱▱▱▱ 34%"""
    percent = max(0.0, min(100.0, percent))
    filled = int(round(width * percent / 100))
    return f"{'▰' * filled}{'▱' * (width - filled)}  <b>{percent:.0f}%</b>"


def effect(name: str | None = None) -> str | None:
    """Telegram xabar effekti ID si (faqat shaxsiy chatlarda ishlaydi)."""
    if name is None:
        return None
    return EFFECTS.get(name)


async def typing(bot: Bot, chat_id: int, action: str = ChatAction.TYPING) -> None:
    with contextlib.suppress(Exception):
        await bot.send_chat_action(chat_id, action)


async def keep_action(bot: Bot, chat_id: int, action: str, stop: asyncio.Event) -> None:
    """Uzoq davom etuvchi ish davomida chat action'ni ushlab turadi."""
    while not stop.is_set():
        await typing(bot, chat_id, action)
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=4.5)


class Loader:
    """Jonli yuklanish animatsiyasi.

    Foydalanish:
        async with Loader(message, "⬇️ Yuklanmoqda…", frames="download") as ld:
            ...uzoq ish...
            await ld.set_text("🎛 Konvertatsiya…")
            await ld.set_percent(42)
        # chiqishda xabar avtomatik o'chadi (yoki finish() bilan yakuniy matn qoladi)
    """

    def __init__(
        self,
        message: Message,
        text: str,
        *,
        frames: str | Iterable[str] = "spinner",
        interval: float = 0.55,
        bar: bool = False,
        percent_source: "callable | None" = None,
    ) -> None:
        self._src = message
        self._text = text
        self._frames = tuple(FRAME_SETS.get(frames, SPINNER)) if isinstance(frames, str) else tuple(frames)
        self._interval = interval
        self._bar = bar or percent_source is not None
        self._percent = 0.0
        self._percent_source = percent_source
        self._msg: Message | None = None
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()
        self._dirty = asyncio.Event()

    # ── kontekst menejeri ──
    async def __aenter__(self) -> "Loader":
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.stop()

    async def start(self) -> "Loader":
        with contextlib.suppress(Exception):
            self._msg = await self._src.answer(self._render(self._frames[0]))
        if self._msg:
            self._task = asyncio.create_task(self._run())
        return self

    def _render(self, frame: str) -> str:
        line = f"{frame}  {self._text}"
        if self._bar:
            line += f"\n\n{progress_bar(self._percent)}"
        return line

    async def _run(self) -> None:
        i = 0
        while not self._stop.is_set():
            i += 1
            if self._percent_source is not None:
                with contextlib.suppress(Exception):
                    self._percent = float(self._percent_source())
            with contextlib.suppress(TelegramBadRequest, Exception):
                await self._msg.edit_text(self._render(self._frames[i % len(self._frames)]))
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(self._stop.wait(), timeout=self._interval)

    async def set_text(self, text: str) -> None:
        self._text = text

    async def set_percent(self, percent: float) -> None:
        self._bar = True
        self._percent = percent

    async def step(self, text: str, percent: float | None = None) -> None:
        self._text = text
        if percent is not None:
            self._bar = True
            self._percent = percent

    async def finish(self, text: str | None = None, *, delete: bool = False) -> None:
        """Animatsiyani to'xtatib, yakuniy matnni qoldiradi yoki xabarni o'chiradi."""
        await self._halt()
        if not self._msg:
            return
        if delete or text is None:
            with contextlib.suppress(Exception):
                await self._msg.delete()
            self._msg = None
        else:
            with contextlib.suppress(Exception):
                await self._msg.edit_text(text)

    async def stop(self) -> None:
        await self._halt()
        if self._msg:
            with contextlib.suppress(Exception):
                await self._msg.delete()
            self._msg = None

    async def _halt(self) -> None:
        self._stop.set()
        if self._task:
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await self._task
            self._task = None

    @property
    def message(self) -> Message | None:
        return self._msg


async def reveal(message: Message, lines: list[str], *, delay: float = 0.35):
    """Matnni qator-qator "yozilayotgandek" chiqaradi (kirish ekrani uchun)."""
    msg = await message.answer(lines[0])
    acc = lines[0]
    for line in lines[1:]:
        await asyncio.sleep(delay)
        acc += "\n" + line
        with contextlib.suppress(Exception):
            await msg.edit_text(acc)
    return msg


def random_effect(*candidates: str) -> str | None:
    """Berilganlardan tasodifiy effekt (ro'yxat bo'sh bo'lsa — barchasidan)."""
    pool = list(candidates) or list(EFFECTS.keys())
    return EFFECTS.get(random.choice(pool))
