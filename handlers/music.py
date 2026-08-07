"""MediaGo — 2-bo'lim: musiqa topish.

To'rtta usul: matn (nom/ijrochi) · ovozli xabar · video · rasm (skrinshot).
Topilgan qo'shiq mp3 ko'rinishida yuboriladi.
"""
from __future__ import annotations

import asyncio
import contextlib
import html
import re
from pathlib import Path

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from config import EFFECTS, INCOMING_LIMIT_BYTES, INCOMING_LIMIT_MB
from core import storage
from core.animations import Loader, keep_action, typing
from core.files import save_tg_file
from core.i18n import t
from core.states import Music
from core.ui import edit_or_send, refresh_markup
from keyboards import kb
from services import ads, downloader, music, videotools

router = Router(name="music")

_GATE = asyncio.Semaphore(3)

_STATE_BY_MODE = {
    "text": Music.waiting_text,
    "voice": Music.waiting_voice,
    "video": Music.waiting_video,
    "photo": Music.waiting_photo,
}
_ASK_BY_MODE = {
    "text": "mu_ask_text",
    "voice": "mu_ask_voice",
    "video": "mu_ask_video",
    "photo": "mu_ask_photo",
}


# ──────────────────────────── bo'lim ────────────────────────────────

async def open_section(message: Message, lang: str) -> None:
    await message.answer(t("mu_intro", lang), reply_markup=kb.music_menu(lang))


@router.callback_query(F.data == "nav:mu")
async def cb_open(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    await callback.answer()
    await edit_or_send(callback, t("mu_intro", lang), kb.music_menu(lang))


@router.callback_query(F.data.startswith("mu:"))
async def cb_mode(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    mode = callback.data.split(":", 1)[1]
    if mode not in _STATE_BY_MODE:
        await callback.answer()
        return

    if mode == "photo" and not music.ocr_available():
        await callback.answer()
        await edit_or_send(callback, t("mu_ocr_missing", lang), kb.music_menu(lang))
        return
    if mode in ("voice", "video") and not music.shazam_available():
        await callback.answer()
        await edit_or_send(callback, t("mu_shazam_missing", lang), kb.music_menu(lang))
        return

    await state.set_state(_STATE_BY_MODE[mode])
    await callback.answer()
    await edit_or_send(callback, t(_ASK_BY_MODE[mode], lang), kb.cancel_home(lang))


# ──────────────────────────── matn orqali ───────────────────────────

@router.message(Music.waiting_text, F.text)
async def on_text(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await _search_and_show(message, (message.text or "").strip(), lang)


async def _search_and_show(message: Message, query: str, lang: str) -> None:
    if not query:
        await message.answer(t("mu_not_found", lang), reply_markup=kb.music_menu(lang))
        return

    loader = Loader(message, t("mu_searching", lang), frames="music", interval=0.45)
    await loader.start()
    try:
        result = await music.search_all(query)
    finally:
        await loader.stop()

    if not result.tracks:
        await message.answer(t("mu_not_found", lang), reply_markup=kb.music_menu(lang))
        return

    await _show_page(message, _store_result(result), 0, lang)


def _store_result(result: music.SearchResult) -> str:
    """Qidiruv natijasini tokenga saqlaydi — sahifalash uchun."""
    return storage.put_token(
        {
            "query": result.query,
            "artist": result.artist,
            "main_count": result.main_count,
            "chart": result.title,
            "tracks": [
                {
                    "title": tr.title,
                    "artist": tr.artist,
                    "url": tr.url,
                    "q": tr.query,
                    # trend ro'yxatida — qaysi davlat trendi ekani (bayroq)
                    **({"flag": tr.flag} if tr.flag else {}),
                }
                for tr in result.tracks
            ],
        }
    )


def _page_text(data: dict, page: int, lang: str) -> str:
    tracks = data["tracks"]
    pages = max(1, (len(tracks) + kb.PER_PAGE - 1) // kb.PER_PAGE)
    page = max(0, min(page, pages - 1))
    artist = data.get("artist") or ""
    main_count = int(data.get("main_count") or 0)
    chart = data.get("chart") or ""

    # «top:uz» / «new:uz» — bitta davlat charti
    if chart.startswith("top:"):
        code = chart.split(":", 1)[1]
        return t(
            "mu_list_country_top",
            lang,
            flag=str(music.REGIONS.get(code, {}).get("flag") or "🌍"),
            country=t(f"cn_{code}", lang),
            n=len(tracks),
            page=page + 1,
            pages=pages,
        )

    if chart.startswith("new:"):
        code = chart.split(":", 1)[1]
        return t(
            "mu_list_country",
            lang,
            flag=str(music.REGIONS.get(code, {}).get("flag") or "🌍"),
            country=t(f"cn_{code}", lang),
            n=len(tracks),
            page=page + 1,
            pages=pages,
        )

    if chart in ("top", "new"):
        return t(
            "mu_list_chart",
            lang,
            icon="🔥" if chart == "top" else "📈",
            title=t(f"mu_chart_{chart}", lang),
            sub=t(f"mu_chart_{chart}_sub", lang),
            n=len(tracks),
            page=page + 1,
            pages=pages,
        )

    if artist and main_count:
        others = len(tracks) - main_count
        extra = t("mu_list_extra", lang, k=others) if others > 0 else ""
        return t(
            "mu_list_artist",
            lang,
            artist=html.escape(artist),
            n=main_count,
            extra=extra,
            page=page + 1,
            pages=pages,
        )
    return t(
        "mu_list_plain",
        lang,
        query=html.escape(data.get("query") or ""),
        n=len(tracks),
        page=page + 1,
        pages=pages,
    )


async def _show_page(message: Message, token: str, page: int, lang: str) -> None:
    data = storage.get_token(token)
    if not data:
        await message.answer(t("dl_expired", lang), reply_markup=kb.music_menu(lang))
        return
    await message.answer(
        _page_text(data, page, lang),
        reply_markup=kb.music_page(
            lang,
            token,
            data["tracks"],
            page,
            main_artist=data.get("artist") or "",
            main_count=int(data.get("main_count") or 0),
            chart=data.get("chart") or "",
        ),
    )


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


# ─────────────────── 🔥 Top mashhur · 📈 Trend yangi ────────────────

@router.callback_query(F.data.startswith("mupick:"))
async def cb_pick_countries(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    """Top yoki Trend: avval davlatlar ro'yxati chiqadi."""
    kind = callback.data.split(":", 1)[1]
    if kind not in ("top", "new"):
        await callback.answer()
        return

    await state.clear()
    await callback.answer()
    if kind == "top":
        await edit_or_send(callback, t("mu_top_pick", lang), kb.top_countries(lang))
    else:
        await edit_or_send(callback, t("mu_trend_pick", lang), kb.trend_countries(lang))


# Eski tugmalar (muc:pick / muc:topick) — hali ochiq xabarlarda ishlasin
@router.callback_query(F.data.in_({"muc:pick", "muc:topick"}))
async def cb_pick_countries_legacy(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    kind = "new" if callback.data == "muc:pick" else "top"
    await state.clear()
    await callback.answer()
    if kind == "top":
        await edit_or_send(callback, t("mu_top_pick", lang), kb.top_countries(lang))
    else:
        await edit_or_send(callback, t("mu_trend_pick", lang), kb.trend_countries(lang))


@router.callback_query(F.data.startswith("muct:"))
async def cb_country_chart(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    """Bitta davlatning hozirgi trend qo'shiqlari."""
    code = callback.data.split(":", 1)[1]
    if code not in music.REGIONS:
        await callback.answer()
        return

    await state.clear()
    await callback.answer()
    message = callback.message
    if message is None:
        return

    loader = Loader(
        message,
        t("mu_country_loading", lang, country=t(f"cn_{code}", lang)),
        frames="wave",
        interval=0.3,
    )
    await loader.start()
    try:
        result = await music.charts("new", lang, limit=50, country=code)
    except Exception:
        result = music.SearchResult("new", "", [], 0, f"new:{code}")
    finally:
        await loader.stop()

    if not result.tracks:
        await message.answer(t("mu_not_found", lang), reply_markup=kb.trend_countries(lang))
        return

    await _show_page(message, _store_result(result), 0, lang)


@router.callback_query(F.data.startswith("mucp:"))
async def cb_country_top(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    """Bitta davlatning eng mashhur qo'shiqlari."""
    code = callback.data.split(":", 1)[1]
    if code not in music.REGIONS:
        await callback.answer()
        return

    await state.clear()
    await callback.answer()
    message = callback.message
    if message is None:
        return

    loader = Loader(
        message,
        t("mu_country_loading_top", lang, country=t(f"cn_{code}", lang)),
        frames="spark",
        interval=0.3,
    )
    await loader.start()
    try:
        result = await music.charts("top", lang, limit=50, country=code)
    except Exception:
        result = music.SearchResult("top", "", [], 0, f"top:{code}")
    finally:
        await loader.stop()

    if not result.tracks:
        await message.answer(t("mu_not_found", lang), reply_markup=kb.top_countries(lang))
        return

    await _show_page(message, _store_result(result), 0, lang)


@router.callback_query(F.data.startswith("mucw:"))
async def cb_world_chart(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    """Dunyo bo'ylab top/trend (davlatlar ro'yxatidan «Dunyo bo'ylab»)."""
    kind = callback.data.split(":", 1)[1]
    if kind not in ("top", "new"):
        await callback.answer()
        return

    await state.clear()
    await callback.answer()
    message = callback.message
    if message is None:
        return

    loader = Loader(
        message,
        t("mu_chart_loading" if kind == "top" else "mu_chart_loading_new", lang),
        frames="spark" if kind == "top" else "wave",
        interval=0.3,
    )
    await loader.start()
    try:
        result = await music.charts(kind, lang, limit=50)
    except Exception:
        result = music.SearchResult(kind, "", [], 0, kind)
    finally:
        await loader.stop()

    if not result.tracks:
        back = kb.top_countries(lang) if kind == "top" else kb.trend_countries(lang)
        await message.answer(t("mu_not_found", lang), reply_markup=back)
        return

    await _show_page(message, _store_result(result), 0, lang)


@router.callback_query(F.data.startswith("muc:"))
async def cb_chart(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    """Eski tugmalar: top/new/pick/topick — hammasi davlatlar ro'yxatiga ochiladi."""
    kind = callback.data.split(":", 1)[1]
    await state.clear()
    await callback.answer()

    # Avvalgi menyulardagi «Top mashhur» / «Trend» — to'g'ridan chart emas, davlatlar
    if kind in ("top", "topick"):
        await edit_or_send(callback, t("mu_top_pick", lang), kb.top_countries(lang))
        return
    if kind in ("new", "pick"):
        await edit_or_send(callback, t("mu_trend_pick", lang), kb.trend_countries(lang))
        return


@router.callback_query(F.data.startswith("mup:"))
async def cb_page(callback: CallbackQuery, lang: str) -> None:
    """Sahifani almashtirish — xabar joyida yangilanadi."""
    try:
        _, token, raw_page = callback.data.split(":", 2)
        page = int(raw_page)
    except ValueError:
        await callback.answer()
        return

    data = storage.get_token(token)
    if not data:
        await callback.answer(t("dl_expired", lang), show_alert=True)
        return

    await callback.answer()
    await edit_or_send(
        callback,
        _page_text(data, page, lang),
        kb.music_page(
            lang,
            token,
            data["tracks"],
            page,
            main_artist=data.get("artist") or "",
            main_count=int(data.get("main_count") or 0),
            chart=data.get("chart") or "",
        ),
    )


# ──────────────────────────── ovoz orqali ───────────────────────────

@router.message(Music.waiting_voice, F.voice | F.audio | F.video_note)
async def on_voice(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    file = message.voice or message.audio or message.video_note
    await _recognize_flow(
        message, file.file_id, ".ogg" if message.voice else ".mp4", lang,
        file_size=file.file_size or 0,
    )


@router.message(Music.waiting_video, F.video | F.animation | F.document)
async def on_video(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    file = message.video or message.animation or message.document
    await _recognize_flow(message, file.file_id, ".mp4", lang, file_size=file.file_size or 0)


async def _recognize_flow(
    message: Message, file_id: str, suffix: str, lang: str, *, file_size: int = 0
) -> None:
    if not music.shazam_available():
        await message.answer(t("mu_shazam_missing", lang), reply_markup=kb.music_menu(lang))
        return

    # Telegram botlarga foydalanuvchidan 20 MB gacha fayl olishga ruxsat beradi
    if file_size and file_size > INCOMING_LIMIT_BYTES:
        await message.answer(
            t("in_too_big", lang, size=f"{file_size / 1024 / 1024:.1f}", limit=INCOMING_LIMIT_MB),
            reply_markup=kb.music_menu(lang),
        )
        return

    loader = Loader(message, t("mu_listening", lang), frames="wave", interval=0.28)
    await loader.start()
    src: Path | None = None
    wav: Path | None = None
    try:
        src = await save_tg_file(message.bot, file_id, suffix)
        await loader.set_text(t("mu_recognizing", lang))
        wav = await videotools.to_recognition_wav(src, seconds=20)
        track = await music.recognize(wav)
    except Exception:
        track = None
    finally:
        await loader.stop()
        downloader.cleanup(wav)
        downloader.cleanup(src)

    if not track:
        await message.answer(t("mu_not_found", lang), reply_markup=kb.music_menu(lang))
        return

    await message.answer(
        t("mu_recognized", lang, title=html.escape(track.title), artist=html.escape(track.artist))
    )

    # aniqlangan qo'shiq + o'sha ijrochining boshqa qo'shiqlari
    result = await music.search_all(track.query)
    already = any(
        tr.title.lower() == track.title.lower() and music.same_artist(tr.artist, track.artist)
        for tr in result.tracks
    )
    if not result.tracks:
        result = music.SearchResult(track.query, track.artist, [track], 1)
    elif not already:
        result = music.SearchResult(
            result.query,
            result.artist or track.artist,
            [track] + result.tracks,
            result.main_count + 1,
        )
    await _show_page(message, _store_result(result), 0, lang)


# ──────────────────────────── rasm orqali ───────────────────────────

@router.message(Music.waiting_photo, F.photo | F.document)
async def on_photo(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    if not music.ocr_available():
        await message.answer(t("mu_ocr_missing", lang), reply_markup=kb.music_menu(lang))
        return

    file_id = message.photo[-1].file_id if message.photo else message.document.file_id
    loader = Loader(message, t("mu_reading", lang), frames="spinner", interval=0.35)
    await loader.start()
    path: Path | None = None
    try:
        path = await save_tg_file(message.bot, file_id, ".jpg")
        text = await music.ocr_text(path)
    except Exception:
        text = ""
    finally:
        await loader.stop()
        downloader.cleanup(path)

    if not text:
        await message.answer(t("mu_ocr_empty", lang), reply_markup=kb.music_menu(lang))
        return

    await _search_and_show(message, text, lang)


# ───────────────── yuborilgan videodan musiqa topish ────────────────

@router.callback_query(F.data.startswith("vm:"))
async def cb_video_music(callback: CallbackQuery, lang: str) -> None:
    data = storage.get_token(callback.data.split(":", 1)[1])
    if not data:
        await callback.answer(t("dl_expired", lang), show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await _recognize_flow(callback.message, data["file_id"], ".mp4", lang)


@router.callback_query(F.data.startswith("va:"))
async def cb_video_audio(callback: CallbackQuery, lang: str) -> None:
    """Yuborilgan videodan audio ajratib beradi."""
    data = storage.get_token(callback.data.split(":", 1)[1])
    if not data:
        await callback.answer(t("dl_expired", lang), show_alert=True)
        return
    await callback.answer()
    message = callback.message
    if message is None:
        return

    loader = Loader(message, t("dl_converting", lang), frames="music", interval=0.4)
    await loader.start()
    src: Path | None = None
    mp3: Path | None = None
    try:
        src = await save_tg_file(message.bot, data["file_id"], ".mp4")
        mp3 = await videotools.extract_audio(src, fmt="mp3")
        meta = await videotools.probe(mp3)
        await typing(message.bot, message.chat.id, ChatAction.UPLOAD_VOICE)
        await message.answer_audio(
            audio=FSInputFile(mp3),
            title="MediaGo audio",
            performer="MediaGo",
            duration=int(meta.get("duration") or 0),
        )
    except Exception as e:
        await message.answer(t("dl_error", lang, err=html.escape(str(e)[:180])))
    finally:
        await loader.stop()
        downloader.cleanup(mp3)
        downloader.cleanup(src)


# ──────────────────────── qo'shiqni yuklab berish ───────────────────

def _track_key(data: dict, query: str) -> str:
    """Kesh kaliti: bir marta yuborilgan qo'shiq qayta yuklanmaydi."""
    url = (data.get("url") or "").strip()
    if url:
        return f"mp3:{url}"
    return "mp3q:" + re.sub(r"[^a-z0-9а-яё]+", "", query.lower())[:120]


async def send_track(
    message: Message, data: dict, user_id: int, lang: str, *, offer_save: bool = True
) -> bool:
    """Qo'shiqni mp3 ko'rinishida yuboradi.

    `data` — {"title", "artist", "url", "q"/"query"} ko'rinishidagi lug'at:
    qidiruv natijasi ham, playlistdagi yozuv ham shu shaklga tushadi.

    Qo'shiq playlistga **avtomatik qo'shilmaydi** — xabar ostida
    «🎶 Musiqa playlistiga yuklash» tugmasi chiqadi (`offer_save`).

    TEZLIK: avval Telegram keshi tekshiriladi — o'sha qo'shiq ilgari
    yuborilgan bo'lsa, `file_id` orqali bir zumda yuboriladi.
    """
    title = (data.get("title") or "—")
    artist = (data.get("artist") or "")
    query = data.get("q") or data.get("query") or f"{title} {artist}".strip()
    key = _track_key(data, query)

    markup = None
    if offer_save:
        token = storage.put_token(
            {"track": {"title": title, "artist": artist, "url": data.get("url"), "q": query}}
        )
        markup = kb.save_track(lang, token)

    async def deliver(audio, duration: int) -> Message:
        me = await message.bot.me()
        return await message.answer_audio(
            audio=audio,
            title=title[:60],
            performer=artist[:40] or "—",
            duration=duration,
            caption=f"🎵 <b>{html.escape(title)}</b>\n👤 {html.escape(artist)}\n\n🤖 @{me.username}",
            reply_markup=markup,
            message_effect_id=EFFECTS["heart"] if message.chat.type == "private" else None,
        )

    # ── tez yo'l: allaqachon Telegram'da bor ──
    cached = await storage.a(storage.cached_media, key)
    if cached:
        try:
            await typing(message.bot, message.chat.id, ChatAction.UPLOAD_VOICE)
            await deliver(cached["file_id"], cached["duration"])
            await storage.a(storage.bump, "downloads")
            await ads.after_download(message, user_id, "music")
            return True
        except Exception:
            # file_id eskirgan/yaroqsiz — keshdan olib tashlab, odatdagidek yuklaymiz
            await storage.a(storage.drop_cached_media, key)

    sent: Message | None = None
    async with _GATE:
        loader = Loader(message, t("mu_downloading", lang), frames="download", interval=0.5)
        await loader.start()
        path: Path | None = None
        try:
            # YouTube natijasi bo'lsa — aniq havoladan, aks holda nom bo'yicha qidiramiz
            if data.get("url"):
                path = await downloader.download_audio(data["url"])
            else:
                path = await downloader.search_audio(query)
            meta = await videotools.probe(path)

            stop = asyncio.Event()
            action = asyncio.create_task(
                keep_action(message.bot, message.chat.id, ChatAction.UPLOAD_VOICE, stop)
            )
            try:
                sent = await deliver(FSInputFile(path), int(meta.get("duration") or 0))
            finally:
                stop.set()
                with contextlib.suppress(Exception):
                    await action
        except Exception as e:
            await message.answer(t("dl_error", lang, err=html.escape(str(e)[:180])))
        finally:
            await loader.stop()
            downloader.cleanup(path)

    if sent is None:
        return False

    # Keyingi safar shu qo'shiq bir zumda yuborilishi uchun file_id saqlanadi
    if sent.audio:
        await storage.a(
            storage.cache_media, key, sent.audio.file_id, "audio", sent.audio.duration or 0
        )

    await storage.a(storage.bump, "downloads")
    await ads.after_download(message, user_id, "music")
    return True


@router.callback_query(F.data.startswith("mut:"))
async def cb_download_track(callback: CallbackQuery, lang: str) -> None:
    """Ro'yxatdagi qo'shiqni yuklab beradi (token + indeks bo'yicha)."""
    try:
        _, token, raw_idx = callback.data.split(":", 2)
        idx = int(raw_idx)
    except ValueError:
        await callback.answer()
        return

    listing = storage.get_token(token)
    if not listing or not (0 <= idx < len(listing.get("tracks") or [])):
        await callback.answer(t("dl_expired", lang), show_alert=True)
        return

    data = listing["tracks"][idx]
    await callback.answer()
    if callback.message is None:
        return
    await send_track(callback.message, data, callback.from_user.id, lang)


@router.callback_query(F.data.startswith("mus:"))
async def cb_save_track(callback: CallbackQuery, lang: str) -> None:
    """Yuborilgan qo'shiqni musiqa playlistiga qo'shadi (foydalanuvchi xohlasa)."""
    token = callback.data.split(":", 1)[1]
    payload = storage.get_token(token)
    track = (payload or {}).get("track")
    if not track:
        await callback.answer(t("dl_expired", lang), show_alert=True)
        return

    added = await storage.a(
        storage.playlist_add,
        callback.from_user.id,
        track.get("title") or "—",
        track.get("artist") or "",
        track.get("url"),
        track.get("q"),
    )
    await callback.answer(t("pl_saved" if added else "pl_exists", lang))
    await refresh_markup(callback, kb.save_track(lang, token, saved=True))
