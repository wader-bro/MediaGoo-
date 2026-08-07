"""
╔══════════════════════════════════════════════════════════════╗
║                        ✨  M E D I A G O  ✨                  ║
║        Telegram media bot — download · music · circle · nick  ║
╚══════════════════════════════════════════════════════════════╝

Ishga tushirish:
    1) pip install -r requirements.txt
    2) .env.example  →  .env  (BOT_TOKEN ni yozing)
    3) python tools/make_assets.py     # logo + intro.gif yaratadi
    4) python bot.py
"""
from __future__ import annotations

import asyncio
import contextlib
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.enums import ParseMode
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramNetworkError,
    TelegramNotFound,
    TelegramRetryAfter,
)
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeAllPrivateChats, ErrorEvent

from admin import setup_admin_router
from config import ADMIN_IDS, BOT_TOKEN, LOCAL_API_URL, MAX_FILE_MB, uses_postgres
from core import botinfo, storage
from core.i18n import LANGUAGES
from core.middleware import (
    BanMiddleware,
    ForceSubMiddleware,
    LanguageMiddleware,
    RetryAfterMiddleware,
    ThrottleMiddleware,
)
from database import init_db, shutdown_db
from database import repo
from handlers import setup_routers
from services import downloader, videotools

_LOG_DIR = Path(__file__).parent / "logs"
_LOG_DIR.mkdir(exist_ok=True)

# Sana ham yoziladi — log bir necha kunga cho'zilganda vaqtni aniqlash uchun.
# Fayl handleri konsoldan mustaqil: bot qanday ishga tushirilsa ham log saqlanadi.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(),
        RotatingFileHandler(
            _LOG_DIR / "bot.log",
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        ),
    ],
)
log = logging.getLogger("mediago")

COMMANDS = {
    "uz": [
        ("start", "🚀 Botni ishga tushirish"),
        ("menu", "🏠 Asosiy menyu"),
        ("playlists", "🎶 Playlistlar"),
        ("lang", "🌍 Tilni o'zgartirish"),
        ("help", "❓ Yordam"),
    ],
    "ru": [
        ("start", "🚀 Запустить бота"),
        ("menu", "🏠 Главное меню"),
        ("playlists", "🎶 Плейлисты"),
        ("lang", "🌍 Сменить язык"),
        ("help", "❓ Помощь"),
    ],
    "en": [
        ("start", "🚀 Start the bot"),
        ("menu", "🏠 Main menu"),
        ("playlists", "🎶 Playlists"),
        ("lang", "🌍 Change language"),
        ("help", "❓ Help"),
    ],
}


async def set_commands(bot: Bot) -> None:
    for code in LANGUAGES:
        cmds = [BotCommand(command=c, description=d) for c, d in COMMANDS.get(code, COMMANDS["uz"])]
        await bot.set_my_commands(
            cmds,
            scope=BotCommandScopeAllPrivateChats(),
            language_code=None if code == "uz" else code,
        )


# Telegram tomonidan qaytariladigan, bizga bog'liq bo'lmagan holatlar.
# Bular nosozlik emas — foydalanuvchi botni bloklagan, guruhdan chiqarilgan va h.k.
_EXPECTED_BAD_REQUEST = (
    "message is not modified",
    "message to delete not found",
    "message to edit not found",
    "message can't be deleted",
    "query is too old",
    "message identifier is not specified",
    "chat not found",
    "user is deactivated",
)


async def on_error(event: ErrorEvent) -> bool:
    """Global xato ishlovchisi — bitta xato butun botni to'xtatib qo'ymasligi uchun."""
    exc = event.exception

    # Bot bloklangan / guruhdan chiqarilgan / chat o'chirilgan
    if isinstance(exc, (TelegramForbiddenError, TelegramNotFound)):
        log.info("Telegram rad etdi (kutilgan): %s", str(exc)[:160])
        return True

    # Oqim cheklovi — RetryAfterMiddleware qayta urinib ko'rgan, lekin kutish
    # juda uzoq bo'lgan. Bu nosozlik emas, traceback kerak emas.
    if isinstance(exc, TelegramRetryAfter):
        log.warning("Oqim cheklovi o'tmadi (%s s): %s", exc.retry_after, str(exc)[:160])
        return True

    # Xabar o'zgarmagan, eskirgan tugma va shunga o'xshash ahamiyatsiz holatlar
    if isinstance(exc, TelegramBadRequest):
        text = str(exc).lower()
        if any(marker in text for marker in _EXPECTED_BAD_REQUEST):
            log.debug("Telegram (ahamiyatsiz): %s", str(exc)[:160])
            return True

    # Qolgani — haqiqiy nosozlik, to'liq traceback bilan yoziladi.
    # `exc_info=exc` — traceback qaysi kontekstdan chaqirilganidan qat'i nazar ilinadi.
    update_id = getattr(event.update, "update_id", "?")
    log.error("Kutilmagan xato (update %s): %s", update_id, exc, exc_info=exc)
    return True


async def janitor() -> None:
    """Har 30 daqiqada eski vaqtinchalik fayllarni tozalaydi."""
    while True:
        await asyncio.sleep(1800)
        await asyncio.to_thread(downloader.sweep_old, 3600)


async def main() -> None:
    if not BOT_TOKEN:
        log.error("BOT_TOKEN topilmadi! .env faylini to'ldiring (.env.example dan nusxa oling).")
        sys.exit(1)

    if not videotools.ffmpeg_available():
        log.warning("ffmpeg topilmadi — doira video va audio konvertatsiya ishlamaydi.")

    # Cookie holati — serverda YouTube/Instagram cheklovlarining asosiy sababi
    log.info("%s", downloader.cookies_status())

    # Eski SQLite bazasi — mavjud funksiyalar avvalgidek shundan foydalanadi
    storage.init()

    # Yangi baza (PostgreSQL / SQLite zaxira) — faqat admin panel uchun.
    # Ulanib bo'lmasa bot baribir to'liq ishlaydi, faqat admin panel o'chib turadi.
    db_ok = await init_db()
    repo.set_ready(db_ok)
    if db_ok:
        # Admin bazasi botdan keyinroq qo'shilgan — undan oldingi foydalanuvchilar
        # faqat eski bazada qolgan va statistikada sanalmasdi. Bir marta ko'chiramiz.
        moved = await repo.import_legacy_users()
        if moved:
            log.info("Eski bazadan %s ta foydalanuvchi statistikaga qo'shildi", moved)

        # Panel orqali qo'shilgan adminlar — ular `.env` da emas, bazada
        from admin.admins import load_saved_admins

        extra = await load_saved_admins()
        if extra:
            log.info("Panel orqali qo'shilgan %s ta admin tiklandi", extra)

        log.info(
            "Admin panel tayyor · adminlar: %s · baza: %s",
            len(ADMIN_IDS) or "yo'q",
            "PostgreSQL" if uses_postgres() else "SQLite (zaxira)",
        )
        if not ADMIN_IDS:
            log.warning(
                "ADMIN_IDS bo'sh — /admin buyrug'i hech kimga ishlamaydi. "
                ".env da ADMIN_IDS ni to'ldiring."
            )

    session = None
    if LOCAL_API_URL:
        # Lokal Bot API server — 2 GB gacha fayl yuborish imkonini beradi
        session = AiohttpSession(api=TelegramAPIServer.from_base(LOCAL_API_URL))
        log.info("Lokal Bot API server ishlatilmoqda: %s (limit %s MB)", LOCAL_API_URL, MAX_FILE_MB)

    bot = Bot(
        token=BOT_TOKEN,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
    )
    # Har qanday API chaqiruvi oqim cheklovida avtomatik takrorlanadi
    bot.session.middleware(RetryAfterMiddleware())

    dp = Dispatcher(storage=MemoryStorage())

    # Tartib muhim: til → oqim cheklovi → bloklash → majburiy obuna
    dp.update.outer_middleware(LanguageMiddleware())
    dp.update.outer_middleware(ThrottleMiddleware())
    dp.update.outer_middleware(BanMiddleware())
    dp.update.outer_middleware(ForceSubMiddleware())

    # Admin panel — eng birinchi router (faqat ADMIN_IDS uchun ochiladi)
    dp.include_router(setup_admin_router())
    dp.include_router(setup_routers())

    dp.errors.register(on_error)

    # Bu yerdan keyingi har qanday xatoda ham sessiya va baza yopilishi shart,
    # aks holda «Unclosed client session» ogohlantirishi bilan tugaydi.
    janitor_task: asyncio.Task | None = None
    try:
        try:
            me = await bot.me()
        except TelegramNetworkError as e:
            log.error(
                "Telegram API ga ulanib bo'lmadi — internet yoki VPN ni tekshiring: %s",
                str(e)[:200],
            )
            return

        # «Guruhga qo'shish» tugmasi uchun username klaviaturalarga kerak bo'ladi
        botinfo.set_username(me.username)
        log.info("MediaGo ishga tushdi → @%s (id: %s)", me.username, me.id)

        await set_commands(bot)
        janitor_task = asyncio.create_task(janitor())

        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        if janitor_task is not None:
            janitor_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await janitor_task
        await shutdown_db()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("MediaGo to'xtatildi. 👋")
