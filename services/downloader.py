"""MediaGo — media yuklovchi (Instagram / YouTube / TikTok / Snapchat va boshqalar).

yt-dlp ustiga qurilgan yupqa, asinxron qatlam.
"""
from __future__ import annotations

import asyncio
import contextlib
import logging
import re
import shutil
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import aiohttp
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

from config import COOKIES_FILE, DOWNLOAD_DIR, MAX_FILE_BYTES

log = logging.getLogger("mediago.downloader")

# ─────────────────────────── platformalar ───────────────────────────

PLATFORMS: dict[str, tuple[str, str, str]] = {
    # kalit: (nomi, ikonka, regex)
    "instagram": ("Instagram", "🟣", r"(?:instagram\.com|instagr\.am|ig\.me)"),
    "youtube":   ("YouTube",   "🔴", r"(?:youtube\.com|youtu\.be|yt\.be|music\.youtube\.com)"),
    "tiktok":    ("TikTok",    "⚫️", r"(?:tiktok\.com|vt\.tiktok\.com|vm\.tiktok\.com|douyin\.com)"),
    "snapchat":  ("Snapchat",  "🟡", r"(?:snapchat\.com|t\.snapchat\.com)"),
    "facebook":  ("Facebook",  "🔵", r"(?:facebook\.com|fb\.watch|fb\.com)"),
    "twitter":   ("X / Twitter", "⬛️", r"(?:twitter\.com|x\.com|t\.co)"),
    "pinterest": ("Pinterest", "🟥", r"(?:pinterest\.[a-z.]+|pin\.it)"),
    "likee":     ("Likee",     "🟩", r"(?:likee\.video|l\.likee\.video)"),
    "vk":        ("VK",        "🔷", r"(?:vk\.com|vkvideo\.ru)"),
}

URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

IMAGE_EXTS = {"jpg", "jpeg", "png", "webp", "heic", "gif"}

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def find_url(text: str | None) -> str | None:
    if not text:
        return None
    m = URL_RE.search(text)
    return m.group(0).rstrip(").,") if m else None


def detect_platform(url: str) -> tuple[str, str, str]:
    """(kalit, nomi, ikonka) — topilmasa ('generic', 'Link', '🌐')."""
    for key, (name, icon, pattern) in PLATFORMS.items():
        if re.search(pattern, url, re.IGNORECASE):
            return key, name, icon
    return "generic", "Link", "🌐"


# ─────────────────────────── natija turi ────────────────────────────

@dataclass
class Quality:
    """Yuklab olish uchun mavjud sifat varianti."""
    height: int
    size: int = 0          # taxminiy hajm (bayt), 0 — noma'lum
    fps: int = 0
    ext: str = "mp4"

    @property
    def label(self) -> str:
        name = f"{self.height}p" if self.height else "auto"
        if self.fps >= 50:
            name += f"{self.fps}"
        if self.size:
            name += f" · {self.size / 1024 / 1024:.0f} MB"
        return name

    def fits(self, max_bytes: int) -> bool:
        """Hajmi noma'lum bo'lsa — «sig'adi» deb hisoblaymiz (keyin tekshiriladi)."""
        return self.size == 0 or self.size <= max_bytes


@dataclass
class MediaInfo:
    url: str
    platform: str
    platform_name: str
    icon: str
    title: str = ""
    uploader: str = ""
    duration: int = 0
    view_count: int = 0
    thumbnail: str = ""
    has_video: bool = True
    has_audio: bool = True
    images: list[str] = field(default_factory=list)
    qualities: list[Quality] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def duration_str(self) -> str:
        if not self.duration:
            return "—"
        m, s = divmod(int(self.duration), 60)
        h, m = divmod(m, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

    @property
    def views_str(self) -> str:
        n = self.view_count or 0
        if n >= 1_000_000:
            return f"{n / 1_000_000:.1f}M"
        if n >= 1_000:
            return f"{n / 1_000:.1f}K"
        return str(n) if n else "—"


# ─────────────────────────── yt-dlp sozlamalari ─────────────────────

class _YtdlLogger:
    """yt-dlp xabarlarini o'z logimizga yo'naltiradi.

    «Unsupported URL» kabi kutilgan holatlar `debug` darajasida yoziladi —
    ular foydalanuvchiga tushunarli xabar bilan qaytariladi va haqiqiy
    nosozlik hisoblanmaydi.
    """

    EXPECTED = (
        "unsupported url",
        "no video formats",
        "is not a valid url",
        "video unavailable",
        "private video",
        "requested format is not available",
    )

    # Sayt bizni robot deb hisoblagan holatlar — cookie kerak yoki eskirgan.
    # Bu server (data-markaz IP) da eng ko'p uchraydigan nosozlik, shuning
    # uchun alohida, aniq maslahat bilan logga yoziladi.
    BOT_CHECK = (
        "confirm you're not a bot",
        "confirm you are not a bot",
        "sign in to confirm",
        "login required",
        "this content isn't available",
        "rate-limit reached",
        "429",
    )

    def debug(self, msg: str) -> None:
        log.debug("yt-dlp: %s", msg)

    def info(self, msg: str) -> None:
        log.debug("yt-dlp: %s", msg)

    def warning(self, msg: str) -> None:
        log.debug("yt-dlp: %s", msg)

    def error(self, msg: str) -> None:
        text = str(msg)
        low = text.lower()
        if any(marker in low for marker in self.BOT_CHECK):
            _warn_cookies(text)
        elif any(marker in low for marker in self.EXPECTED):
            log.debug("yt-dlp (kutilgan): %s", text)
        else:
            log.warning("yt-dlp: %s", text)


# «Bot emasligingizni tasdiqlang» ogohlantirishi har bir so'rovda takrorlanmasin
_last_cookie_warning = 0.0


def _warn_cookies(detail: str) -> None:
    global _last_cookie_warning
    now = time.time()
    if now - _last_cookie_warning < 300:      # 5 daqiqada bir marta yetarli
        log.debug("yt-dlp (bot tekshiruvi): %s", detail)
        return
    _last_cookie_warning = now

    # DIQQAT: YouTube uchun cookie yechim EMAS (COOKIE_SKIP ga qarang) —
    # u yerda proxy yoki PO token kerak bo'ladi.
    if not COOKIES_FILE:
        advice = "Instagram/Facebook uchun .env da COOKIES_FILE ni to'ldiring."
    elif not Path(COOKIES_FILE).exists():
        advice = f"cookies fayli topilmadi: {COOKIES_FILE}"
    else:
        advice = "cookies fayli eskirgan bo'lishi mumkin — yangilang."
    log.warning(
        "Sayt bizni robot deb hisobladi. %s "
        "YouTube bo'lsa cookie yordam bermaydi — proxy yoki PO token kerak. Tafsilot: %s",
        advice, detail[:200],
    )


def cookies_status() -> str:
    """Cookie holati — ishga tushganda logga yoziladi."""
    if not COOKIES_FILE:
        return "cookies: sozlanmagan (YouTube/Instagram cheklashi mumkin)"
    path = Path(COOKIES_FILE)
    if not path.exists():
        return f"cookies: FAYL YO'Q — {path}"
    try:
        lines = [
            ln for ln in path.read_text("utf-8", errors="ignore").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")
        ]
    except Exception as e:
        return f"cookies: o'qib bo'lmadi ({e})"
    if not lines:
        return f"cookies: fayl bo'sh — {path}"
    domains = {ln.split("\t", 1)[0].lstrip(".") for ln in lines if "\t" in ln}
    known = sorted(
        d for d in domains
        if any(k in d for k in ("youtube", "google", "instagram", "facebook", "tiktok"))
    )
    listing = ", ".join(known[:4]) if known else "tanish domen yo'q"
    skipped = ", ".join(sorted(COOKIE_SKIP))
    return f"cookies: {len(lines)} ta yozuv · {listing} · ishlatilmaydi: {skipped}"


# Cookie ATAYIN ishlatilmaydigan platformalar.
#
# YouTube: login qilingan sessiyaga YouTube faqat SABR/DRM bilan himoyalangan
# formatlarni beradi va yt-dlp ularni yuklay olmaydi — natijada "Requested
# format is not available" xatosi chiqadi. O'lchangan (2026-08): cookiesiz
# muvaffaqiyatli (5.7 MB mp3, 12s), cookie bilan barcha player_client'larda
# xato. Shu sababli cookie faqat undan foyda bo'ladigan saytlarga beriladi
# (Instagram, Facebook — yopiq post va rate-limit uchun).
COOKIE_SKIP: frozenset[str] = frozenset({"youtube"})


def _wants_cookies(url: str | None) -> bool:
    if not COOKIES_FILE or not Path(COOKIES_FILE).exists():
        return False
    if not url:
        return True
    # "ytsearch1:..." — bu ham YouTube, lekin regex'ga tushmaydi
    if url.lower().startswith(("ytsearch", "ytsearchdate")):
        return False
    return detect_platform(url)[0] not in COOKIE_SKIP


def _base_opts(url: str | None = None) -> dict[str, Any]:
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "logger": _YtdlLogger(),
        "noprogress": True,
        "noplaylist": True,
        "ignoreerrors": False,
        "retries": 3,
        "fragment_retries": 3,
        "socket_timeout": 30,
        "nocheckcertificate": True,
        # TEZLIK sozlamalari:
        #  • parallel bo'laklar — DASH/HLS oqimlarini bir necha kanalda tortadi
        #  • 10 MB lik bo'laklar — YouTube'ning bitta ulanishdagi tezlik
        #    cheklovini aylanib o'tadi (kichik bo'laklar sekinroq)
        #  • kattaroq bufer — diskka yozish uzilishlarini kamaytiradi
        "concurrent_fragment_downloads": 16,
        "http_chunk_size": 10 * 1024 * 1024,
        "buffersize": 1024 * 64,
        "restrictfilenames": True,
        "http_headers": {"User-Agent": USER_AGENT},
        "extractor_args": {
            # TikTok'ning suvsiz (watermark'siz) versiyasini afzal ko'ramiz
            "tiktok": {"api_hostname": ["api22-normal-c-useast2a.tiktokv.com"]},
        },
    }
    if _wants_cookies(url):
        opts["cookiefile"] = COOKIES_FILE
    return opts


def _work_dir() -> Path:
    d = DOWNLOAD_DIR / f"{int(time.time())}_{uuid.uuid4().hex[:8]}"
    d.mkdir(parents=True, exist_ok=True)
    return d


# ─────────────────────────── ma'lumot olish ─────────────────────────

def _extract_sync(url: str) -> dict[str, Any]:
    opts = _base_opts(url) | {"skip_download": True}
    with YoutubeDL(opts) as ydl:
        return ydl.extract_info(url, download=False)


def _collect_images(info: dict[str, Any]) -> list[str]:
    """Post ichidagi rasm URL'larini yig'adi (Instagram karusel, Pinterest, …)."""
    urls: list[str] = []

    def add(u: str | None) -> None:
        if u and u.startswith("http") and u not in urls:
            urls.append(u)

    def best_thumb(node: dict[str, Any]) -> str | None:
        thumbs = node.get("thumbnails") or []
        if not thumbs:
            return node.get("thumbnail")
        ranked = sorted(
            thumbs,
            key=lambda th: (th.get("preference") or 0, (th.get("width") or 0) * (th.get("height") or 0)),
        )
        return ranked[-1].get("url")

    def walk(node: dict[str, Any]) -> None:
        if not isinstance(node, dict):
            return
        ext = (node.get("ext") or "").lower()
        vcodec = node.get("vcodec")
        # rasm sifatidagi element
        if ext in IMAGE_EXTS or (node.get("_type") == "image"):
            add(node.get("url") or best_thumb(node))
        # faqat rasmdan iborat post (video yo'q)
        elif not node.get("entries") and vcodec == "none" and node.get("acodec") == "none":
            add(node.get("url"))
        for entry in node.get("entries") or []:
            walk(entry)

    walk(info)

    if not urls:  # hech bo'lmasa muqova rasmi
        add(best_thumb(info))
        for entry in info.get("entries") or []:
            if isinstance(entry, dict):
                add(best_thumb(entry))
    return urls[:10]  # Telegram media guruhi limiti


def _has_stream(info: dict[str, Any], kind: str) -> bool:
    key = "vcodec" if kind == "video" else "acodec"
    formats = info.get("formats") or []
    if formats:
        return any((f.get(key) or "none") != "none" for f in formats)
    for entry in info.get("entries") or []:
        if isinstance(entry, dict) and _has_stream(entry, kind):
            return True
    return (info.get(key) or "none") != "none"


def _collect_qualities(info: dict[str, Any]) -> list[Quality]:
    """Mavjud video sifatlarini (balandlik + taxminiy hajm) yig'adi."""
    formats = info.get("formats") or []
    if not formats:
        for entry in info.get("entries") or []:
            if isinstance(entry, dict) and entry.get("formats"):
                formats = entry["formats"]
                break

    # audio oqimining eng kichik hajmi — video+audio birikmasini baholash uchun
    audio_size = 0
    for f in formats:
        if (f.get("vcodec") or "none") == "none" and (f.get("acodec") or "none") != "none":
            size = f.get("filesize") or f.get("filesize_approx") or 0
            if size and (audio_size == 0 or size < audio_size):
                audio_size = size

    best: dict[int, Quality] = {}
    for f in formats:
        height = int(f.get("height") or 0)
        if not height or (f.get("vcodec") or "none") == "none":
            continue
        size = int(f.get("filesize") or f.get("filesize_approx") or 0)
        if size and (f.get("acodec") or "none") == "none":
            size += audio_size          # alohida audio qo'shiladi
        fps = int(f.get("fps") or 0)
        current = best.get(height)
        # bir balandlik uchun eng ishonchli (hajmi ma'lum va kichikroq) variantni olamiz
        if current is None or (size and (current.size == 0 or size < current.size)):
            best[height] = Quality(height=height, size=size, fps=fps, ext=f.get("ext") or "mp4")

    return [best[h] for h in sorted(best, reverse=True)]


def pick_height(qualities: list[Quality], max_bytes: int, *, cap: int = 1080) -> int:
    """Limitga sig'adigan eng yuqori sifatni tanlaydi."""
    usable = [q for q in qualities if q.height <= cap]
    for q in usable:                       # balandlikdan pastga qarab
        if q.fits(max_bytes):
            return q.height
    return min((q.height for q in usable), default=360)


# Tahlil natijasi keshi — bir xil havola qayta yuborilsa darrov javob beradi.
# Har bir tahlil ~2 soniya tarmoq vaqti oladi, shuning uchun bu sezilarli.
_INFO_CACHE: dict[str, tuple[float, "MediaInfo"]] = {}
_INFO_TTL = 600.0        # 10 daqiqa
_INFO_MAX = 200


def _cache_get(url: str) -> "MediaInfo | None":
    item = _INFO_CACHE.get(url)
    if not item:
        return None
    stamp, info = item
    if time.time() - stamp > _INFO_TTL:
        _INFO_CACHE.pop(url, None)
        return None
    return info


def _cache_put(url: str, info: "MediaInfo") -> None:
    if len(_INFO_CACHE) >= _INFO_MAX:
        oldest = sorted(_INFO_CACHE.items(), key=lambda kv: kv[1][0])[: _INFO_MAX // 4]
        for key, _ in oldest:
            _INFO_CACHE.pop(key, None)
    _INFO_CACHE[url] = (time.time(), info)


async def get_info(url: str, *, use_cache: bool = True) -> MediaInfo:
    if use_cache:
        cached = _cache_get(url)
        if cached is not None:
            log.debug("tahlil keshdan olindi: %s", url[:60])
            return cached

    key, name, icon = detect_platform(url)
    info = await asyncio.to_thread(_extract_sync, url)

    node = info
    if info.get("entries"):
        first = next((e for e in info["entries"] if isinstance(e, dict)), None)
        if first:
            node = {**first, "entries": info["entries"]}

    media = MediaInfo(
        url=url,
        platform=key,
        platform_name=name,
        icon=icon,
        title=(node.get("title") or node.get("description") or "").strip()[:180] or "—",
        uploader=(node.get("uploader") or node.get("channel") or node.get("uploader_id") or "—")[:80],
        duration=int(node.get("duration") or 0),
        view_count=int(node.get("view_count") or 0),
        thumbnail=node.get("thumbnail") or "",
        has_video=_has_stream(info, "video"),
        has_audio=_has_stream(info, "audio"),
        images=_collect_images(info),
        qualities=_collect_qualities(node if node.get("formats") else info),
        raw=info,
    )
    _cache_put(url, media)
    return media


# ─────────────────────────── yuklab olish ───────────────────────────

ProgressCb = Callable[[float], None] | None


def _hook(progress: ProgressCb):
    def inner(d: dict[str, Any]) -> None:
        if not progress or d.get("status") != "downloading":
            return
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        done = d.get("downloaded_bytes") or 0
        if total:
            with contextlib.suppress(Exception):
                progress(min(99.0, done * 100 / total))

    return inner


def _picked_file(info: dict[str, Any], out_dir: Path) -> Path | None:
    reqs = info.get("requested_downloads") or []
    for r in reqs:
        p = r.get("filepath") or r.get("_filename")
        if p and Path(p).exists():
            return Path(p)
    for entry in info.get("entries") or []:
        if isinstance(entry, dict):
            p = _picked_file(entry, out_dir)
            if p:
                return p
    files = sorted(out_dir.glob("*"), key=lambda f: f.stat().st_size, reverse=True)
    return files[0] if files else None


def _download_sync(url: str, out_dir: Path, opts: dict[str, Any]) -> Path | None:
    merged = _base_opts(url) | opts
    merged["outtmpl"] = str(out_dir / "%(title).60B_%(id)s.%(ext)s")
    with YoutubeDL(merged) as ydl:
        info = ydl.extract_info(url, download=True)
    return _picked_file(info, out_dir)


# Havolaning imzosi eskirsa YouTube «403 Forbidden» qaytaradi — bu nosozlik
# emas, shunchaki havolani qaytadan olish kerak. Foydalanuvchi xato o'rniga
# faylni olishi uchun bunday holatda jimgina qayta urinamiz.
_RETRYABLE = ("403", "forbidden", "expired", "unable to download video data")


async def _download(url: str, out_dir: Path, opts: dict[str, Any], attempts: int = 3) -> Path | None:
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            return await asyncio.to_thread(_download_sync, url, out_dir, opts)
        except DownloadError as e:
            last = e
            text = str(e).lower()
            if not any(marker in text for marker in _RETRYABLE) or attempt == attempts - 1:
                raise
            log.debug("qayta urinish (%s/%s): %s", attempt + 1, attempts, text[:120])
            await asyncio.sleep(0.6 * (attempt + 1))
    if last:
        raise last
    return None


async def download_video(url: str, *, progress: ProgressCb = None, max_height: int = 1080) -> Path:
    """Videoni mp4 ko'rinishida yuklaydi.

    TEZLIK: bu yerda `FFmpegVideoRemuxer` postprocessor **ishlatilmaydi**.
    `merge_output_format="mp4"` allaqachon mp4 idish beradi, remuxer esa
    tayyor faylni yana boshidan oxirigacha qayta o'rab chiqardi va
    yuklash vaqtini ikki barobarga oshirardi (o'lchangan: 9.7s → 4.6s).
    Natija mp4 bo'lmagan kamdan-kam holatda pastda o'zimiz o'giramiz.
    """
    out = _work_dir()
    opts = {
        "format": (
            f"bv*[height<={max_height}][ext=mp4]+ba[ext=m4a]/"
            f"b[height<={max_height}][ext=mp4]/"
            f"bv*[height<={max_height}]+ba/b[ext=mp4]/b"
        ),
        "merge_output_format": "mp4",
        "progress_hooks": [_hook(progress)],
    }
    path = await _download(url, out, opts)
    if not path:
        raise DownloadError("Fayl topilmadi")

    if path.suffix.lower() != ".mp4":
        from services import videotools
        path = await videotools.remux_mp4(path)
    return path


async def download_audio(url: str, *, progress: ProgressCb = None, bitrate: str = "192") -> Path:
    """Audioni ajratib, mp3 qilib qaytaradi.

    TEZLIK: ffmpeg barcha yadrolarda ishlaydi (`-threads 0`) va faqat audio
    oqimi tortiladi — video umuman yuklanmaydi.
    """
    out = _work_dir()
    opts = {
        "format": "ba[ext=m4a]/ba/b",
        "progress_hooks": [_hook(progress)],
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": bitrate},
            {"key": "FFmpegMetadata"},
            {"key": "EmbedThumbnail", "already_have_thumbnail": False},
        ],
        "postprocessor_args": {"ffmpeg": ["-threads", "0"]},
        "writethumbnail": True,
    }
    path = await _download(url, out, opts)
    if not path:
        raise DownloadError("Audio topilmadi")
    if path.suffix.lower() != ".mp3":
        mp3 = path.with_suffix(".mp3")
        if mp3.exists():
            path = mp3
    return path


async def download_images(urls: list[str], *, limit: int = 10) -> list[Path]:
    """Rasm URL'larini diskka yuklaydi."""
    out = _work_dir()
    paths: list[Path] = []
    timeout = aiohttp.ClientTimeout(total=90)
    async with aiohttp.ClientSession(timeout=timeout, headers={"User-Agent": USER_AGENT}) as session:
        for i, u in enumerate(urls[:limit]):
            try:
                async with session.get(u) as resp:
                    if resp.status != 200:
                        continue
                    data = await resp.read()
            except Exception:
                continue
            if not data or len(data) > MAX_FILE_BYTES:
                continue
            ext = "jpg"
            ctype = (resp.headers.get("Content-Type") or "").lower()
            for cand in ("png", "webp", "gif", "jpeg"):
                if cand in ctype:
                    ext = "jpg" if cand == "jpeg" else cand
                    break
            p = out / f"img_{i + 1:02d}.{ext}"
            p.write_bytes(data)
            paths.append(p)
    return paths


async def search_audio(query: str, *, progress: ProgressCb = None) -> Path:
    """Qidiruv so'rovi bo'yicha YouTube'dan birinchi natijaning audiosini yuklaydi."""
    safe = re.sub(r"[\r\n]+", " ", query).strip()[:120]
    return await download_audio(f"ytsearch1:{safe}", progress=progress)


# ─────────────────────────── tozalash ───────────────────────────────

def cleanup(path: Path | None) -> None:
    """Fayl va uning vaqtinchalik papkasini (ichki papkalari bilan) o'chiradi."""
    if not path:
        return
    with contextlib.suppress(Exception):
        if path.exists():
            path.unlink()

    # ish papkasini butunlay olib tashlaymiz (qismlar uchun ichki papka ham bo'lishi mumkin)
    with contextlib.suppress(Exception):
        folder = path.parent
        while folder != DOWNLOAD_DIR and folder.parent != folder:
            if folder.parent == DOWNLOAD_DIR:
                shutil.rmtree(folder, ignore_errors=True)
                return
            folder = folder.parent


def cleanup_many(paths: list[Path]) -> None:
    for p in paths:
        cleanup(p)


def sweep_old(max_age_sec: int = 3600) -> None:
    """Eski vaqtinchalik papkalarni tozalaydi (fon vazifasi)."""
    now = time.time()
    with contextlib.suppress(Exception):
        for folder in DOWNLOAD_DIR.iterdir():
            if not folder.is_dir():
                continue
            if now - folder.stat().st_mtime < max_age_sec:
                continue
            shutil.rmtree(folder, ignore_errors=True)
