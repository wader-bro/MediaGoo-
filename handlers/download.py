"""MediaGo — 1-bo'lim: Instagram / YouTube / TikTok / Snapchat yuklovchisi.

SHAXSIY CHATDA
──────────────
Havola yuborilganda <b>Video · Audio · Rasm · Info · Doira</b> tugmalari chiqadi.
Tugmalar hech qachon yo'qolmaydi: bosilgani ✅ bilan belgilanadi, ammo
qayta bosilsa yana ishlaydi — bitta havoladan hamma turdagi faylni olish mumkin.

GURUH VA KANALLARDA
───────────────────
Tugmalar umuman ko'rsatilmaydi: havola tashlanishi bilan bot <b>faqat
videoni</b> yuklab, o'sha xabarga javob qilib yuboradi. Guruhda menyu
chiqarish ham, savol berish ham chatni bezovta qiladi — shuning uchun
tanilmagan havola yoki xatolikda bot umuman jim turadi.
"""
from __future__ import annotations

import asyncio
import contextlib
import html
import logging
import re
from pathlib import Path

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, InputMediaPhoto, Message

from config import EFFECTS, MAX_FILE_BYTES, MAX_FILE_MB
from core import storage
from core.animations import Loader, keep_action, typing
from core.i18n import t
from core.states import Download
from core.ui import edit_or_send, refresh_markup
from database import repo
from keyboards import kb
from services import ads, downloader, videotools

router = Router(name="download")
log = logging.getLogger("mediago.download")

# Bir vaqtning o'zida ko'p yuklamalarni cheklaymiz (serverni himoya qilish)
_GATE = asyncio.Semaphore(3)


# ──────────────────────────── bo'limga kirish ───────────────────────

async def open_section(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(Download.waiting_link)
    await message.answer(t("dl_intro", lang), reply_markup=kb.download_menu(lang))


@router.callback_query(F.data == "nav:dl")
async def cb_open(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await callback.answer()
    await state.set_state(Download.waiting_link)
    await edit_or_send(callback, t("dl_intro", lang), kb.download_menu(lang))


# ──────────────────────────── havolani qabul qilish ─────────────────

@router.message(Download.waiting_link, F.text)
async def on_link(message: Message, state: FSMContext, lang: str) -> None:
    await handle_link(message, state, lang)


async def handle_link(message: Message, state: FSMContext, lang: str) -> None:
    """Havolani tahlil qilib, format tugmalarini chiqaradi.

    Guruh va kanallarda tugmalar chiqmaydi — video darhol yuboriladi.
    """
    if message.chat.type != "private":
        await group_auto_video(message, lang)
        return

    url = downloader.find_url(message.text or message.caption)
    if not url:
        await message.answer(t("dl_bad_link", lang), reply_markup=kb.cancel_home(lang))
        return

    await typing(message.bot, message.chat.id)
    loader = Loader(message, t("dl_analyzing", lang), frames="spinner", interval=0.4)
    await loader.start()
    try:
        info = await downloader.get_info(url)
    except Exception as e:
        await loader.stop()
        # Telegram kanali va shunga o'xshash havolalar — xom yt-dlp xatosi o'rniga tushuntirish
        if _is_unsupported(url, e):
            await message.answer(t("dl_unsupported", lang), reply_markup=kb.cancel_home(lang))
        else:
            await message.answer(
                t("dl_error", lang, err=html.escape(_short_err(e))),
                reply_markup=kb.cancel_home(lang),
            )
        return
    finally:
        with contextlib.suppress(Exception):
            await loader.stop()

    token = storage.put_token(_pack(url, info))

    await state.clear()
    await message.answer(
        t(
            "dl_found",
            lang,
            icon=info.icon,
            platform=info.platform_name,
            title=f"📌 <b>{html.escape(info.title[:120])}</b>",
        ),
        reply_markup=kb.download_formats(lang, token),
    )


def _pack(url: str, info) -> dict:
    """Tahlil natijasini tugmalar/yuklash uchun oddiy lug'atga o'giradi."""
    return {
        "url": url,
        "platform": info.platform,
        "platform_name": info.platform_name,
        "icon": info.icon,
        "title": info.title,
        "uploader": info.uploader,
        "duration": info.duration,
        "duration_str": info.duration_str,
        "views_str": info.views_str,
        "images": info.images,
        "has_video": info.has_video,
        "has_audio": info.has_audio,
        "qualities": [
            {"height": q.height, "size": q.size, "fps": q.fps} for q in info.qualities
        ],
        "used": set(),
    }


# ────────────────────── guruh / kanal: to'g'ridan video ─────────────

async def group_auto_video(message: Message, lang: str) -> None:
    """Guruhda havola tashlansa — videoni darhol yuklab, javob qilib yuboradi.

    Guruhda bot iloji boricha kam gapirishi kerak, aks holda uni chatdan
    chiqarib yuborishadi. Shuning uchun bu yerda hech qanday menyu, savol
    yoki «tushunmadim» yo'q: video chiqsa — yuboriladi, chiqmasa — jimlik.
    """
    url = downloader.find_url(message.text or message.caption)
    if not url:
        return

    # Faqat tanilgan media saytlari. Guruhdagi oddiy havolalarga (yangilik,
    # do'kon, hujjat…) bot umuman aralashmasligi kerak.
    platform, _name, _icon = downloader.detect_platform(url)
    if platform == "generic":
        return

    await typing(message.bot, message.chat.id, ChatAction.UPLOAD_VIDEO)
    try:
        info = await downloader.get_info(url)
    except Exception as e:
        log.info("Guruhda tahlil bo'lmadi (%s): %s", platform, _short_err(e))
        return

    if not info.has_video:
        return

    data = _pack(url, info)
    async with _GATE:
        try:
            await _deliver_video(message, data, lang, announce=False, quiet=True)
        except Exception as e:
            log.warning("Guruhda yuklab bo'lmadi (%s): %s", platform, _short_err(e))
            return

    await storage.a(storage.bump, "downloads")
    if message.from_user:
        with contextlib.suppress(Exception):
            await repo.log_download(message.from_user.id, "video", platform)


# ──────────────────────────── tugmalar ──────────────────────────────

@router.callback_query(F.data.startswith("dl:"))
async def cb_download(callback: CallbackQuery, lang: str) -> None:
    try:
        _, token, kind = callback.data.split(":", 2)
    except ValueError:
        await callback.answer()
        return

    data = storage.get_token(token)
    if not data:
        await callback.answer(t("dl_expired", lang), show_alert=True)
        return

    await callback.answer()
    message = callback.message
    if message is None:
        return

    if kind == "info":
        await _send_info(message, data, lang)
        _mark_used(token, data, kind)
        await refresh_markup(callback, kb.download_formats(lang, token, data["used"]))
        return

    if kind == "quality":
        qualities = data.get("qualities") or []
        if not qualities:
            await callback.answer(t("dl_no_video", lang), show_alert=True)
            return
        await edit_or_send(
            callback,
            t("dl_quality_title", lang, title=html.escape(data["title"][:100]), limit=MAX_FILE_MB),
            kb.quality_menu(lang, token, qualities, MAX_FILE_BYTES),
        )
        return

    if kind == "back":
        await edit_or_send(
            callback,
            t(
                "dl_found",
                lang,
                icon=data["icon"],
                platform=data["platform_name"],
                title=f"📌 <b>{html.escape(data['title'][:120])}</b>",
            ),
            kb.download_formats(lang, token, data.get("used") or set()),
        )
        return

    async with _GATE:
        try:
            if kind == "video":
                await _deliver_video(message, data, lang, token=token)
            elif kind == "audio":
                await _deliver_audio(message, data, lang, token=token)
            elif kind == "photo":
                await _deliver_photos(message, data, lang, token=token)
            elif kind == "circle":
                await _deliver_circle(message, data, lang)
            else:
                return
        except Exception as e:
            await message.answer(t("dl_error", lang, err=html.escape(_short_err(e))))
            return

    _mark_used(token, data, kind)
    await refresh_markup(callback, kb.download_formats(lang, token, data["used"]))
    await storage.a(storage.bump, "downloads")
    await ads.after_download(message, callback.from_user.id, kind, data.get("platform"))


@router.callback_query(F.data.startswith("dlq:"))
async def cb_quality(callback: CallbackQuery, lang: str) -> None:
    """Tanlangan sifatda yuklab beradi (kerak bo'lsa qismlarga bo'lib)."""
    try:
        _, token, raw_height = callback.data.split(":", 2)
        height = int(raw_height)
    except ValueError:
        await callback.answer()
        return

    data = storage.get_token(token)
    if not data:
        await callback.answer(t("dl_expired", lang), show_alert=True)
        return

    await callback.answer()
    if callback.message is None:
        return

    async with _GATE:
        try:
            await _deliver_video(callback.message, data, lang, height=height, announce=False, token=token)
        except Exception as e:
            await callback.message.answer(t("dl_error", lang, err=html.escape(_short_err(e))))
            return

    _mark_used(token, data, "video")
    await refresh_markup(callback, kb.download_formats(lang, token, data["used"]))
    await storage.a(storage.bump, "downloads")
    await ads.after_download(callback.message, callback.from_user.id, "video", data.get("platform"))


# ─────────────── playlistga o'tkazish («…o'tkazilsinmi?») ───────────

@router.callback_query(F.data.startswith("plsave:"))
async def cb_save_audio(callback: CallbackQuery, lang: str) -> None:
    """Havoladan yuklangan qo'shiqni musiqa playlistiga qo'shadi."""
    token = callback.data.split(":", 1)[1]
    data = storage.get_token(token)
    if not data:
        await callback.answer(t("dl_expired", lang), show_alert=True)
        return

    title = (data.get("title") or "").strip() or (data.get("platform_name") or "MediaGo")
    artist = (data.get("uploader") or "").strip()
    added = await storage.a(
        storage.playlist_add,
        callback.from_user.id,
        title,
        artist,
        data.get("url"),
        f"{artist} {title}".strip(),
    )
    await callback.answer(t("pl_saved" if added else "pl_exists", lang))
    await refresh_markup(callback, kb.save_audio(lang, token, saved=True))


@router.callback_query(F.data.startswith("mplsave:"))
async def cb_save_media(callback: CallbackQuery, lang: str) -> None:
    """Havolani media playlistga qo'shadi."""
    token = callback.data.split(":", 1)[1]
    data = storage.get_token(token)
    if not data:
        await callback.answer(t("dl_expired", lang), show_alert=True)
        return

    added = await storage.a(
        storage.media_add,
        callback.from_user.id,
        (data.get("title") or "").strip(),
        data.get("url") or "",
        data.get("platform_name") or "",
        data.get("icon") or "",
    )
    await callback.answer(t("mpl_saved" if added else "mpl_exists", lang))
    await refresh_markup(callback, kb.save_media(lang, token, saved=True))


def _mark_used(token: str, data: dict, kind: str) -> None:
    used = set(data.get("used") or set())
    used.add(kind)
    data["used"] = used
    storage.update_token(token, used=used)


# ──────────────────────────── yetkazib berish ───────────────────────

async def _send_info(message: Message, data: dict, lang: str) -> None:
    await message.answer(
        t(
            "dl_info",
            lang,
            title=html.escape(data["title"][:120]),
            uploader=html.escape(data["uploader"]),
            duration=data["duration_str"],
            views=data["views_str"],
            platform=data["platform_name"],
        )
    )


async def _caption(message: Message, data: dict, lang: str, meta: str = "") -> str:
    me = await message.bot.me()
    return t(
        "dl_caption",
        lang,
        icon=data["icon"],
        title=html.escape(data["title"][:120]),
        meta=meta,
        bot=me.username,
    )


class _Progress:
    """yt-dlp foizini Loader'ga uzatuvchi ko'prik."""

    def __init__(self) -> None:
        self.value = 0.0

    def __call__(self, percent: float) -> None:
        self.value = percent

    def read(self) -> float:
        return self.value


async def _send_cached(
    message: Message, key: str, kind: str, data: dict, lang: str, token: str, quiet: bool = False
) -> bool:
    """Ilgari yuborilgan faylni `file_id` orqali bir zumda qaytaradi.

    Telegram bir marta yuklangan faylni o'zida saqlaydi — shuning uchun
    o'sha havola qayta so'ralganda yuklab olish ham, qayta yuklash ham
    kerak emas: javob soniyalar o'rniga darhol keladi.
    """
    cached = await storage.a(storage.cached_media, key)
    if not cached:
        return False

    try:
        await typing(
            message.bot,
            message.chat.id,
            ChatAction.UPLOAD_VIDEO if kind == "video" else ChatAction.UPLOAD_VOICE,
        )
        if kind == "video":
            await _video_sender(message)(
                video=cached["file_id"],
                caption=await _caption(message, data, lang, "⚡️"),
                duration=cached["duration"],
                supports_streaming=True,
                reply_markup=kb.save_media(lang, token) if token else None,
            )
        else:
            await message.answer_audio(
                audio=cached["file_id"],
                title=data["title"][:60] or "MediaGo",
                performer=data["uploader"][:40] or "MediaGo",
                duration=cached["duration"],
                caption=await _caption(message, data, lang, "🎵 MP3 · 192 kbps"),
                reply_markup=kb.save_audio(lang, token) if token else None,
            )
    except Exception:
        # file_id yaroqsiz bo'lib qolgan — keshdan olib tashlaymiz
        await storage.a(storage.drop_cached_media, key)
        return False

    if not quiet:
        await message.answer(t("dl_from_cache", lang))
    return True


def _video_sender(message: Message):
    """Videoni yuboruvchi funksiyani tanlaydi.

    Shaxsiy chatda — oddiy xabar. Guruhda esa havola tashlangan xabarga
    javob qilinadi, aks holda gavjum chatda video kimga tegishli ekani
    bilinmay qoladi. Asl xabar yuklash davomida o'chirilgan bo'lsa,
    video yo'qolib ketmasligi uchun javobsiz yuboriladi.
    """
    if message.chat.type == "private":
        return message.answer_video

    async def send(**kwargs):
        try:
            return await message.reply_video(**kwargs)
        except TelegramBadRequest:
            return await message.answer_video(**kwargs)

    return send


async def _guard_size(message: Message, path: Path, lang: str) -> bool:
    size = path.stat().st_size
    if size > MAX_FILE_BYTES:
        await message.answer(t("dl_too_big", lang, size=f"{size / 1024 / 1024:.1f}", limit=MAX_FILE_MB))
        return False
    return True


async def _deliver_video(
    message: Message,
    data: dict,
    lang: str,
    *,
    height: int | None = None,
    announce: bool = True,
    token: str = "",
    quiet: bool = False,
) -> None:
    """Videoni yuboradi.

    Katta videolar uchun:
      1) limitga sig'adigan eng yuqori sifat avtomatik tanlanadi;
      2) baribir sig'masa — video qismlarga bo'lib ketma-ket yuboriladi.
    Shu tariqa uzun/og'ir videolar ham to'liq yetkaziladi.

    `quiet` — guruh rejimi: faqat videoning o'zi yuboriladi, «Tayyor!» va
    shunga o'xshash yordamchi xabarlar chiqmaydi.
    """
    if not data.get("has_video"):
        if not quiet:
            await message.answer(t("dl_no_video", lang))
        return

    qualities = [
        downloader.Quality(height=q["height"], size=q.get("size") or 0, fps=q.get("fps") or 0)
        for q in (data.get("qualities") or [])
    ]

    if height:
        target = height
    else:
        target = downloader.pick_height(qualities, MAX_FILE_BYTES) if qualities else 1080
        top = max((q.height for q in qualities), default=0)
        if announce and top and target < top:
            await message.answer(t("dl_auto_quality", lang, height=target))

    # ── tez yo'l: shu video shu sifatda allaqachon Telegram'da bor ──
    key = f"dlv:{data['url']}:{target}"
    if await _send_cached(message, key, "video", data, lang, token, quiet=quiet):
        return

    prog = _Progress()
    loader = Loader(
        message,
        t("dl_downloading", lang),
        frames="download",
        # Guruhda xabar tahrirlash ham oqim chekloviga kiradi — sekinroq yangilaymiz,
        # aks holda bitta yuklama guruhdagi limitni yeb qo'yadi.
        interval=3.0 if quiet else 0.6,
        percent_source=prog.read,
    )
    await loader.start()
    path: Path | None = None
    parts: list[Path] = []
    try:
        path = await downloader.download_video(data["url"], progress=prog, max_height=target)
        prog.value = 100.0

        if path.stat().st_size <= MAX_FILE_BYTES:
            await loader.set_text(t("dl_uploading", lang))
            sent = await _send_one_video(message, path, data, lang, token=token)
            if sent is not None and sent.video:
                await storage.a(
                    storage.cache_media, key, sent.video.file_id, "video", sent.video.duration or 0
                )
        else:
            # limitdan katta — qismlarga bo'lib yuboramiz
            await loader.set_text(t("dl_splitting", lang))
            parts = await videotools.split_video(path, MAX_FILE_BYTES)
            await loader.set_text(t("dl_uploading", lang))
            await _send_parts(message, parts, data, lang)
            await loader.stop()
            await message.answer(
                t("dl_parts_done", lang, n=len(parts)),
                reply_markup=kb.save_media(lang, token) if token else None,
            )
            return
    finally:
        await loader.stop()
        downloader.cleanup_many(parts)
        downloader.cleanup(path)

    if not quiet:
        await message.answer(t("dl_done", lang))


async def _send_one_video(
    message: Message, path: Path, data: dict, lang: str, *, token: str = ""
) -> Message | None:
    meta = await videotools.probe(path)
    thumb = await videotools.make_thumbnail(path, at=min(1.0, max(0.0, meta.get("duration", 1) / 3)))

    stop = asyncio.Event()
    action = asyncio.create_task(keep_action(message.bot, message.chat.id, ChatAction.UPLOAD_VIDEO, stop))
    try:
        return await _video_sender(message)(
            video=FSInputFile(path),
            caption=await _caption(message, data, lang, f"🎬 {meta.get('width', 0)}×{meta.get('height', 0)}"),
            duration=int(meta.get("duration") or 0),
            width=meta.get("width") or None,
            height=meta.get("height") or None,
            thumbnail=FSInputFile(thumb) if thumb else None,
            supports_streaming=True,
            reply_markup=kb.save_media(lang, token) if token else None,
            message_effect_id=EFFECTS["fire"] if message.chat.type == "private" else None,
        )
    finally:
        stop.set()
        with contextlib.suppress(Exception):
            await action


async def _send_parts(message: Message, parts: list[Path], data: dict, lang: str) -> None:
    total = len(parts)
    title = html.escape(data["title"][:60])
    for i, part in enumerate(parts, 1):
        size = part.stat().st_size
        if size > MAX_FILE_BYTES:
            await message.answer(
                t("dl_part_too_big", lang, i=i, size=f"{size / 1024 / 1024:.1f}")
            )
            continue

        meta = await videotools.probe(part)
        await typing(message.bot, message.chat.id, ChatAction.UPLOAD_VIDEO)
        await message.answer_video(
            video=FSInputFile(part),
            caption=t("dl_part_caption", lang, i=i, n=total, title=title),
            duration=int(meta.get("duration") or 0),
            width=meta.get("width") or None,
            height=meta.get("height") or None,
            supports_streaming=True,
        )


async def _deliver_audio(message: Message, data: dict, lang: str, *, token: str = "") -> None:
    if not data.get("has_audio"):
        await message.answer(t("dl_no_audio", lang))
        return

    # ── tez yo'l: shu havolaning audiosi allaqachon Telegram'da bor ──
    key = f"dla:{data['url']}"
    if await _send_cached(message, key, "audio", data, lang, token):
        return

    prog = _Progress()
    loader = Loader(
        message, t("dl_downloading", lang), frames="music", interval=0.5, percent_source=prog.read
    )
    await loader.start()
    path: Path | None = None
    sent: Message | None = None
    try:
        path = await downloader.download_audio(data["url"], progress=prog)
        prog.value = 100.0
        await loader.set_text(t("dl_converting", lang))

        if not await _guard_size(message, path, lang):
            return

        meta = await videotools.probe(path)
        stop = asyncio.Event()
        action = asyncio.create_task(keep_action(message.bot, message.chat.id, ChatAction.UPLOAD_VOICE, stop))
        try:
            # «🎶 Musiqa playlistiga yuklash» tugmasi audio xabarining ostida turadi
            sent = await message.answer_audio(
                audio=FSInputFile(path),
                title=data["title"][:60] or "MediaGo",
                performer=data["uploader"][:40] or "MediaGo",
                duration=int(meta.get("duration") or data.get("duration") or 0),
                caption=await _caption(message, data, lang, "🎵 MP3 · 192 kbps"),
                reply_markup=kb.save_audio(lang, token) if token else None,
                message_effect_id=EFFECTS["heart"] if message.chat.type == "private" else None,
            )
        finally:
            stop.set()
            with contextlib.suppress(Exception):
                await action
    finally:
        await loader.stop()
        downloader.cleanup(path)

    if sent is not None and sent.audio:
        await storage.a(
            storage.cache_media, key, sent.audio.file_id, "audio", sent.audio.duration or 0
        )
    await message.answer(t("dl_done", lang))


async def _deliver_photos(message: Message, data: dict, lang: str, *, token: str = "") -> None:
    images: list[str] = list(data.get("images") or [])
    if not images:
        await message.answer(t("dl_no_photo", lang))
        return

    loader = Loader(message, t("dl_downloading", lang), frames="dots", interval=0.5)
    await loader.start()
    paths: list[Path] = []
    single = False
    try:
        paths = await downloader.download_images(images)
        if not paths:
            await loader.stop()
            await message.answer(t("dl_no_photo", lang))
            return

        await loader.set_text(t("dl_uploading", lang))
        await typing(message.bot, message.chat.id, ChatAction.UPLOAD_PHOTO)
        caption = await _caption(message, data, lang, f"🖼 ×{len(paths)}")

        if len(paths) == 1:
            await message.answer_photo(
                photo=FSInputFile(paths[0]),
                caption=caption,
                reply_markup=kb.save_media(lang, token) if token else None,
            )
            single = True
        else:
            single = False
            for chunk_start in range(0, len(paths), 10):
                chunk = paths[chunk_start : chunk_start + 10]
                media = [
                    InputMediaPhoto(media=FSInputFile(p), caption=caption if i == 0 and chunk_start == 0 else None)
                    for i, p in enumerate(chunk)
                ]
                await message.answer_media_group(media=media)
    finally:
        await loader.stop()
        downloader.cleanup_many(paths)

    # Media guruhiga tugma biriktirib bo'lmaydi — u alohida xabarda beriladi
    await message.answer(
        t("dl_done", lang),
        reply_markup=None if single or not token else kb.save_media(lang, token),
    )


async def _deliver_circle(message: Message, data: dict, lang: str) -> None:
    """Havoladagi videoni to'g'ridan-to'g'ri doira videoga aylantiradi."""
    if not data.get("has_video"):
        await message.answer(t("dl_no_video", lang))
        return

    prog = _Progress()
    loader = Loader(message, t("dl_downloading", lang), frames="circle", interval=0.45, percent_source=prog.read)
    await loader.start()
    src: Path | None = None
    note: Path | None = None
    try:
        src = await downloader.download_video(data["url"], progress=prog, max_height=720)
        prog.value = 100.0
        await loader.set_text(t("ci_processing", lang))
        note = await videotools.to_video_note(src, "crop")

        if not await _guard_size(message, note, lang):
            return

        await typing(message.bot, message.chat.id, ChatAction.UPLOAD_VIDEO_NOTE)
        meta = await videotools.probe(note)
        await message.answer_video_note(
            video_note=FSInputFile(note),
            duration=int(meta.get("duration") or 0),
            length=512,
        )
    finally:
        await loader.stop()
        downloader.cleanup(note)
        downloader.cleanup(src)

    await message.answer(t("ci_done", lang), reply_markup=kb.back_home(lang))


# ──────────────────────────── yordamchi ─────────────────────────────

_NON_MEDIA_HOSTS = re.compile(
    r"^https?://(?:www\.)?(?:t(?:elegram)?\.me|telegram\.org|wa\.me|discord\.gg)/", re.IGNORECASE
)


def _is_unsupported(url: str, e: Exception) -> bool:
    """Havola umuman media emasmi (Telegram kanali, chat va h.k.)?"""
    if _NON_MEDIA_HOSTS.match(url or ""):
        return True
    text = str(e).lower()
    return "unsupported url" in text or "no video formats" in text


def _short_err(e: Exception) -> str:
    msg = str(e).replace("ERROR: ", "").strip()
    msg = msg.split("\n")[0]
    return msg[:200] or e.__class__.__name__
