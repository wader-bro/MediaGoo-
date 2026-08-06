"""MediaGo — middleware: til, anti-flood, bloklash va majburiy obuna."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.client.session.middlewares.base import BaseRequestMiddleware
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import CallbackQuery, Message, TelegramObject, User

from config import ADMIN_IDS, DEFAULT_LANG, RATE_LIMIT_SEC
from core import storage
from core.i18n import LANGUAGES, t

log = logging.getLogger("mediago.middleware")


class RetryAfterMiddleware(BaseRequestMiddleware):
    """Telegram oqim cheklovida (`Flood control exceeded`) so'rovni takrorlaydi.

    Busiz bitta cheklov tayyor bo'lgan videoni butunlay yo'qotadi: yuborish
    xato beradi, xato haqidagi xabar ham xato beradi va foydalanuvchi umuman
    javob olmaydi. Bu — sessiya darajasidagi middleware, shuning uchun barcha
    API chaqiruvlarini birdek himoya qiladi.
    """

    def __init__(self, retries: int = 3, max_wait: float = 60.0) -> None:
        self.retries = retries
        self.max_wait = max_wait

    async def __call__(self, make_request, bot, method):
        attempt = 0
        while True:
            try:
                return await make_request(bot, method)
            except TelegramRetryAfter as e:
                # Juda uzoq kutish — foydalanuvchini muzlatib qo'ymaymiz, xatoni qaytaramiz
                if attempt >= self.retries or e.retry_after > self.max_wait:
                    raise
                attempt += 1
                log.warning(
                    "Oqim cheklovi (%s): %s s kutamiz, urinish %s/%s",
                    type(method).__name__, e.retry_after, attempt, self.retries,
                )
                await asyncio.sleep(e.retry_after + 0.5)


class LanguageMiddleware(BaseMiddleware):
    """Har bir hodisaga `lang` ni qo'shadi va foydalanuvchini bazaga yozadi."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        if user is None:
            data["lang"] = DEFAULT_LANG
            data["is_new"] = False
            return await handler(event, data)

        is_new = await storage.a(storage.touch_user, user.id, user.username, user.full_name)
        saved = await storage.a(storage.get_lang, user.id)

        if saved:
            lang = saved
        else:
            # Telegram mijoz tilidan taxmin qilamiz, lekin saqlamaymiz —
            # foydalanuvchi baribir tilni o'zi tanlaydi
            guess = (user.language_code or DEFAULT_LANG).split("-")[0].lower()
            lang = guess if guess in LANGUAGES else DEFAULT_LANG

        data["lang"] = lang
        data["is_new"] = is_new
        data["lang_chosen"] = bool(saved)

        # Yangi bazaga ham yozamiz (admin panel statistikasi uchun).
        # Fon vazifasi — asosiy oqimni sekinlashtirmaydi va xato bo'lsa ham to'xtatmaydi.
        from database import repo as _repo

        if _repo.DB_READY:
            with contextlib.suppress(Exception):
                asyncio.create_task(
                    _repo.upsert_user(user.id, user.username, user.full_name, lang)
                )

        return await handler(event, data)


class ThrottleMiddleware(BaseMiddleware):
    """Bir foydalanuvchidan juda tez kelayotgan so'rovlarni yumshoq to'xtatadi.

    Tugmalar uchun to'liq `rate`, oddiy xabarlar uchun esa faqat tasodifiy
    ikki marta yuborishni to'suvchi qisqa oyna ishlatiladi — shunda bot
    hech qachon "javob bermayotgandek" ko'rinmaydi.
    """

    MESSAGE_RATE = 0.35

    def __init__(self, rate: float = RATE_LIMIT_SEC) -> None:
        self.rate = rate
        self._last: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        if user is None or self.rate <= 0:
            return await handler(event, data)

        inner = getattr(event, "event", event)  # Update ichidagi haqiqiy hodisa
        is_callback = isinstance(inner, CallbackQuery)
        limit = self.rate if is_callback else min(self.rate, self.MESSAGE_RATE)

        now = time.monotonic()
        prev = self._last.get(user.id, 0.0)
        if now - prev < limit:
            if is_callback:
                await inner.answer(t("rate_limited", data.get("lang", DEFAULT_LANG)))
            return None
        self._last[user.id] = now
        return await handler(event, data)


class BanMiddleware(BaseMiddleware):
    """Bloklangan foydalanuvchilarni to'xtatadi.

    Baza ishlamasa yoki hech kim bloklanmagan bo'lsa — hech narsa o'zgarmaydi.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        from database import repo

        user: User | None = data.get("event_from_user")
        if user is None or user.id in ADMIN_IDS or not repo.DB_READY:
            return await handler(event, data)

        if not await repo.is_banned(user.id):
            return await handler(event, data)

        lang = data.get("lang", DEFAULT_LANG)
        record = await repo.get_user(user.id)
        reason = t("banned_reason", lang, text=record.ban_reason) if record and record.ban_reason else ""
        text = t("banned", lang, reason=reason)

        inner = getattr(event, "event", event)
        with contextlib.suppress(Exception):
            if isinstance(inner, CallbackQuery):
                await inner.answer(text.replace("<b>", "").replace("</b>", "")[:200], show_alert=True)
            elif isinstance(inner, Message):
                await inner.answer(text)
        return None


class ForceSubMiddleware(BaseMiddleware):
    """Majburiy obuna. Admin panelda yoqilmaguncha umuman ishlamaydi."""

    # Bu buyruq va tugmalar obunadan qat'i nazar ishlashi kerak
    ALLOWED_CALLBACKS = {"sub:check"}
    ALLOWED_COMMANDS = ("/start", "/lang", "/help", "/admin", "/panel")

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        from database import repo
        from services import subscription

        user: User | None = data.get("event_from_user")
        if user is None or user.id in ADMIN_IDS or not repo.DB_READY:
            return await handler(event, data)
        if not await repo.get_flag("force_sub_enabled"):
            return await handler(event, data)

        inner = getattr(event, "event", event)

        if isinstance(inner, CallbackQuery):
            if (inner.data or "") in self.ALLOWED_CALLBACKS:
                return await handler(event, data)
        elif isinstance(inner, Message):
            text = (inner.text or "").strip().lower()
            if text.startswith(self.ALLOWED_COMMANDS):
                return await handler(event, data)
        else:
            return await handler(event, data)

        missing = await subscription.missing_channels(inner.bot, user.id)
        if not missing:
            return await handler(event, data)

        lang = data.get("lang", DEFAULT_LANG)
        markup = subscription.keyboard(lang, missing)
        with contextlib.suppress(Exception):
            if isinstance(inner, CallbackQuery):
                await inner.answer()
                await inner.message.answer(t("sub_required", lang), reply_markup=markup)
            else:
                await inner.answer(t("sub_required", lang), reply_markup=markup)
        return None
