"""MediaGo — musiqa qidiruv va aniqlash.

  • search()        — iTunes / Deezer bo'yicha matnli qidiruv
  • recognize()     — Shazam (ovoz, video, audio fayl)
  • ocr_text()      — rasmdagi yozuvni o'qish (ixtiyoriy, pytesseract)
"""
from __future__ import annotations

import asyncio
import contextlib
import re
from dataclasses import dataclass
from pathlib import Path

import aiohttp
from urllib.parse import quote
from yt_dlp import YoutubeDL

ITUNES = "https://itunes.apple.com/search"
DEEZER = "https://api.deezer.com/search"

_TIMEOUT = aiohttp.ClientTimeout(total=20)


@dataclass
class Track:
    title: str
    artist: str
    artwork: str = ""
    preview: str = ""
    duration: int = 0
    source: str = ""
    url: str = ""          # aniq manba (YouTube) — bo'lsa qayta qidirilmaydi
    views: int = 0         # saralash uchun (mashhurligi)

    @property
    def query(self) -> str:
        return f"{self.artist} - {self.title}".strip(" -")

    @property
    def label(self) -> str:
        s = f"{self.title} — {self.artist}" if self.artist else self.title
        return s[:60] + "…" if len(s) > 61 else s


def _clean(s: str | None) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


# ─────────────────────────── matnli qidiruv ─────────────────────────

async def _itunes(session: aiohttp.ClientSession, query: str, limit: int) -> list[Track]:
    params = {"term": query, "entity": "song", "limit": str(limit), "media": "music"}
    async with session.get(ITUNES, params=params) as r:
        if r.status != 200:
            return []
        data = await r.json(content_type=None)
    out = []
    for it in data.get("results", []):
        out.append(
            Track(
                title=_clean(it.get("trackName")),
                artist=_clean(it.get("artistName")),
                artwork=(it.get("artworkUrl100") or "").replace("100x100", "400x400"),
                preview=it.get("previewUrl") or "",
                duration=int((it.get("trackTimeMillis") or 0) / 1000),
                source="iTunes",
            )
        )
    return [t for t in out if t.title]


async def _deezer(session: aiohttp.ClientSession, query: str, limit: int) -> list[Track]:
    async with session.get(DEEZER, params={"q": query, "limit": str(limit)}) as r:
        if r.status != 200:
            return []
        data = await r.json(content_type=None)
    out = []
    for it in data.get("data", []):
        out.append(
            Track(
                title=_clean(it.get("title")),
                artist=_clean((it.get("artist") or {}).get("name")),
                artwork=(it.get("album") or {}).get("cover_big") or "",
                preview=it.get("preview") or "",
                duration=int(it.get("duration") or 0),
                source="Deezer",
            )
        )
    return [t for t in out if t.title]


# ──────────────────── YouTube (o'zbek musiqasi uchun asosiy manba) ──────────────────
#
# iTunes va Deezer'da O'zbekiston sanatkorlari va repperlari deyarli yo'q,
# shuning uchun qidiruv YouTube bilan to'ldiriladi — o'zbek musiqasi o'sha yerda.

_YT_NOISE = re.compile(
    r"[\(\[]\s*[^)\]]*\b(official|offical|music\s*video|video|audio|lyrics?|lyric|klip|clip|"
    r"premyera|premiere|premera|mv|hd|fhd|4k|tas-?ix|karaoke|minus|cover\s*video)\b[^)\]]*[\)\]]",
    re.IGNORECASE,
)
_YT_TAIL = re.compile(
    r"\s*\|\s*[^|]*\b(official|music|video|audio|klip|clip|premyera|premiere|mv|hd|4k|tas-?ix)\b[^|]*",
    re.IGNORECASE,
)
_YT_SPLIT = re.compile(r"\s+[-–—]\s+")
_HASHTAG = re.compile(r"\s*#[^\s#]+")
# «Yurak | Шохруххон - Юрак» — o'zbek kliplarida nom kirillchada takrorlanadi
_CYR_TAIL = re.compile(r"\s*\|\s*[^|]*[Ѐ-ӿ][^|]*$")


def _clean_yt_title(raw: str) -> str:
    s = _YT_NOISE.sub(" ", raw or "")
    s = _YT_TAIL.sub(" ", s)
    s = _HASHTAG.sub(" ", s)
    s = _CYR_TAIL.sub("", s)
    s = re.sub(r"[\"“”«»]", "", s)
    s = re.sub(r"\s*[|\-–—]\s*$", "", s)
    return _clean(s)


def _yt_search_sync(query: str, limit: int, sp: str | None = None) -> list[dict]:
    """YouTube qidiruvi. `sp` — YouTube filtri (sana/saralash), bo'lsa to'g'ridan-to'g'ri URL ishlatiladi."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "extract_flat": True,
        "skip_download": True,
        "socket_timeout": 20,
        "nocheckcertificate": True,
    }
    if sp:
        opts["playlistend"] = limit
        target = f"https://www.youtube.com/results?search_query={quote(query)}&sp={sp}"
    else:
        target = f"ytsearch{limit}:{query}"

    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(target, download=False) or {}
    return [e for e in (info.get("entries") or []) if isinstance(e, dict)]


async def _youtube(query: str, limit: int, sp: str | None = None) -> list[Track]:
    """YouTube'dan qidiradi — o'zbek sanatkorlari va repperlari shu yerdan topiladi."""
    entries = await asyncio.to_thread(_yt_search_sync, query, limit + 12, sp)
    out: list[Track] = []
    for e in entries:
        duration = int(e.get("duration") or 0)
        # davomiyligi yo'q element — kanal yoki pleylist, qo'shiq emas
        if not duration:
            continue
        # 30 soniyadan qisqa (shorts) va 20 daqiqadan uzun (to'plam/konsert) — o'tkazib yuboramiz
        if not (30 <= duration <= 20 * 60):
            continue

        title = _clean_yt_title(e.get("title") or "")
        if not title:
            continue

        channel = _clean(e.get("channel") or e.get("uploader") or "")
        channel = re.sub(r"\s*[-–—]?\s*(official|music|topic|tv|media|records?)\s*$", "", channel, flags=re.I)

        parts = _YT_SPLIT.split(title, maxsplit=1)
        if len(parts) == 2 and 1 < len(parts[0]) < 45:
            artist, song = _clean(parts[0]), _clean(parts[1])
        else:
            artist, song = channel, title

        thumbs = e.get("thumbnails") or []
        artwork = thumbs[-1].get("url", "") if thumbs else ""

        out.append(
            Track(
                title=song or title,
                artist=artist,
                artwork=artwork,
                duration=duration,
                source="YouTube",
                url=e.get("url") or (f"https://www.youtube.com/watch?v={e['id']}" if e.get("id") else ""),
                views=int(e.get("view_count") or 0),
            )
        )
    return out


# ─────────────────── o'zbekcha so'rovni aniqlash ────────────────────

# Ranjirovka uchun — bu ro'yxatdagi nom uchrasa, YouTube natijalari birinchi chiqadi.
UZ_ARTISTS = {
    # sanatkorlar
    "yulduz usmonova", "sherali jo'rayev", "sherali jurayev", "ozodbek nazarbekov",
    "sevara nazarxon", "shahzoda", "rayhon", "lola", "ziyoda", "manzura",
    "munisa rizayeva", "nilufar usmonova", "dilnoza akbarova", "hulkar abdullayeva",
    "nasiba abdullayeva", "yulduz turdiyeva", "shohruhxon", "shoxruxxon",
    "ulug'bek rahmatullayev", "ulugbek rahmatullayev", "sardor rahimxon",
    "xurshid rasulov", "janob rasul", "jaloliddin ahmadaliyev", "sardor mamadaliyev",
    "otabek mutalxo'jayev", "anvar g'aniyev", "botir qodirov", "sunnatilla",
    "mirjalol nematov", "doniyor bekzod", "farrux xamraev", "ravshan komilov",
    "shahriyor", "sitora", "yodgor mirzajonov", "bekhruz", "ummon", "bojalar",
    "sherzod ergashev", "jasur umirov", "abror muxtor aliy", "mehrigiyo",
    # rep / hip-hop
    "konsta", "shoxrux", "mango", "rayan", "uzrap", "o'zbek rep", "uzbek rap",
}

UZ_HINTS = (
    "qo'shiq", "qoshiq", "koshik", "yangi", "sevgi", "sevaman", "yor", "yorim",
    "dilbar", "jonim", "ona", "vatan", "muhabbat", "hayot", "armon", "sog'inch",
    "o'zbek", "ozbek", "uzbek", "toshkent", "samarqand", "buxoro", "andijon",
    "rep", "reper", "repper",
)


def looks_uzbek(query: str) -> bool:
    """So'rov o'zbekcha yoki o'zbek ijrochisi haqidami?"""
    q = _clean(query).lower()
    if not q:
        return False
    if any(name in q for name in UZ_ARTISTS):
        return True
    if any(word in q for word in UZ_HINTS):
        return True
    # o'zbek lotin alifbosining o'ziga xos belgilari: o‘ g‘ ' ʻ
    return bool(re.search(r"[o0g]['`‘ʻ’]", q))


# ────────────────────────── umumiy qidiruv ──────────────────────────

def _dedupe(tracks: list[Track], limit: int) -> list[Track]:
    seen: set[str] = set()
    unique: list[Track] = []
    for tr in tracks:
        key = re.sub(r"[^a-z0-9а-яё]+", "", f"{tr.title}{tr.artist}".lower())
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(tr)
        if len(unique) >= limit:
            break
    return unique


async def search(query: str, limit: int = 8) -> list[Track]:
    """Qo'shiq nomi / ijrochi bo'yicha qidiradi.

    Manbalar: **YouTube** (o'zbek sanatkorlari va repperlari uchun) +
    iTunes/Deezer (xalqaro katalog). So'rov o'zbekcha bo'lsa — YouTube birinchi.
    """
    query = _clean(query)[:120]
    if not query:
        return []

    uz = looks_uzbek(query)

    async def international() -> list[Track]:
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            for fetch in (_itunes, _deezer):
                with contextlib.suppress(Exception):
                    res = await fetch(session, query, limit)
                    if res:
                        return res
        return []

    async def uzbek() -> list[Track]:
        with contextlib.suppress(Exception):
            return await _youtube(query, limit)
        return []

    intl, yt = await asyncio.gather(international(), uzbek())

    if uz:
        # o'zbekcha so'rov — YouTube natijalari ustun, qolgani to'ldiruvchi
        merged = yt + intl
    else:
        # xalqaro so'rov — rasmiy katalog ustun, YouTube esa katalogda yo'qlarini qo'shadi
        cut = max(3, limit // 2)
        merged = intl[:cut] + yt + intl[cut:]

    return _dedupe(merged, limit)


# ──────────── ijrochi bo'yicha guruhlash va saralash ────────────────

_ART_NOISE = re.compile(r"\b(official|music|topic|tv|media|records?|group|guruh|band)\b", re.I)
# MUHIM: so'z-ajratuvchilar («va», «and», «x») atrofida bo'shliq shart —
# aks holda «Yulduz Usmonova» ichidagi «va» ham ajratuvchi deb topiladi.
_ART_SPLIT = re.compile(r"\s*[,&+]\s*|\s+(?:feat\.?|ft\.?|va|and|x|vs\.?)\s+", re.I)


def _norm_artist(name: str) -> str:
    s = _ART_NOISE.sub(" ", name or "").lower()
    s = s.replace("ʻ", "'").replace("‘", "'").replace("’", "'").replace("`", "'")
    return re.sub(r"[^a-z0-9а-яё]+", "", s)


def _lead_artist(name: str) -> str:
    """«Konsta & Dilnoz» → «Konsta» (asosiy ijrochi)."""
    parts = _ART_SPLIT.split(_clean(name))
    return _clean(parts[0]) if parts and parts[0] else _clean(name)


def same_artist(a: str, b: str) -> bool:
    """Ikki ijrochi nomi bir xilmi (imlo va translitni hisobga olib)."""
    na, nb = _norm_artist(_lead_artist(a)), _norm_artist(_lead_artist(b))
    if not na or not nb:
        return False
    if na == nb or na in nb or nb in na:
        return True
    from difflib import SequenceMatcher
    return SequenceMatcher(None, na, nb).ratio() >= 0.86


def _dominant_artist(query: str, tracks: list[Track]) -> str:
    """So'rov qaysi ijrochiga tegishli ekanini aniqlaydi."""
    if not tracks:
        return ""
    nq = _norm_artist(query)

    # 1) so'rovning o'zi ijrochi nomi bo'lsa — o'shani olamiz
    if nq:
        for tr in tracks[:12]:
            na = _norm_artist(_lead_artist(tr.artist))
            if na and (na == nq or na in nq or nq in na):
                return _lead_artist(tr.artist)

    # 2) aks holda — eng ko'p takrorlangan ijrochi (qo'shiq nomi bo'yicha qidirilgan holat)
    counts: dict[str, tuple[int, str]] = {}
    for tr in tracks[:12]:
        lead = _lead_artist(tr.artist)
        key = _norm_artist(lead)
        if not key:
            continue
        n, label = counts.get(key, (0, lead))
        counts[key] = (n + 1, label)
    if counts:
        best_key = max(counts, key=lambda k: counts[k][0])
        if counts[best_key][0] >= 2:
            return counts[best_key][1]

    # 3) hech nima aniqlanmasa — birinchi natijaning ijrochisi
    return _lead_artist(tracks[0].artist)


@dataclass
class SearchResult:
    query: str
    artist: str                       # asosiy ijrochi
    tracks: list[Track]               # saralangan: avval asosiy ijrochi, keyin boshqalar
    main_count: int = 0               # asosiy ijrochiga tegishli qo'shiqlar soni
    title: str = ""                   # tayyor ro'yxat sarlavhasi (Top / Trend uchun)

    @property
    def total(self) -> int:
        return len(self.tracks)


async def search_all(query: str, limit: int = 48) -> SearchResult:
    """Kengaytirilgan qidiruv: ijrochi aniqlanadi va uning **barcha** qo'shiqlari yig'iladi.

    - Ijrochi ismi yozilsa → o'sha ijrochining qo'shiqlari mashhurligi bo'yicha saralanadi.
    - Qo'shiq nomi yozilsa → avval o'sha qo'shiq ijrochisi aniqlanadi,
      so'ng uning boshqa qo'shiqlari ham qo'shiladi.
    """
    query = _clean(query)[:120]
    if not query:
        return SearchResult(query, "", [])

    base = await search(query, limit=20)
    if not base:
        return SearchResult(query, "", [])

    artist = _dominant_artist(query, base)
    tracks = base

    # ijrochi aniqlangan bo'lsa — uning katalogini alohida so'rov bilan to'ldiramiz
    if artist and _norm_artist(artist) != _norm_artist(query):
        with contextlib.suppress(Exception):
            tracks = base + await search(artist, limit=limit)
    elif artist:
        with contextlib.suppress(Exception):
            tracks = base + await search(f"{artist} qo'shiqlari", limit=limit)

    tracks = _dedupe(tracks, limit + 24)

    if not artist:
        return SearchResult(query, "", tracks)

    mine = [t for t in tracks if same_artist(t.artist, artist)]
    others = [t for t in tracks if not same_artist(t.artist, artist)]
    mine.sort(key=lambda t: t.views, reverse=True)   # mashhurligi bo'yicha

    # Qo'shiq nomi bo'yicha qidirilgan bo'lsa — o'sha qo'shiq ro'yxat boshida tursin
    nq = _norm_artist(query)
    if nq and _norm_artist(artist) != nq:
        hits = [t for t in mine if nq in _norm_artist(t.title)]
        if hits:
            rest = [t for t in mine if t not in hits]
            mine = hits + rest

    return SearchResult(query, artist, mine + others, len(mine))


# ═══════════════════ TOP va TREND ro'yxatlari ═══════════════════════
#
# YouTube qidiruv filtrlari (`sp` — protobuf, base64).
#   Saralash: 3 = ko'rishlar soni bo'yicha
#   Filtr:    yuklangan sana (3 = shu hafta, 4 = shu oy, 5 = shu yil) + tur (video)
_SP_BY_VIEWS = "CAMSAhAB"          # ko'rishlar bo'yicha, vaqt cheklovisiz  → TOP
_SP_MONTH_BY_VIEWS = "CAMSBAgEEAE%3D"   # shu oy + ko'rishlar bo'yicha      → TREND
_SP_YEAR_BY_VIEWS = "CAMSBAgFEAE%3D"    # shu yil + ko'rishlar bo'yicha     → zaxira

# Trend ro'yxatida havaskor yuklamalarni kesish chegarasi
_TREND_MIN_VIEWS = 150_000

# Ro'yxatlarga tushmasligi kerak bo'lgan kontent: to'plamlar, karaoke, AI-kaverlar
_CHART_NOISE = re.compile(
    r"\b(ai\s*[-_]?\s*cover|ai\s*mus|fanmade|karaoke|minus|instrumental|"
    r"to'?plam\w*|hitlar\w*|termasi|popurri|попурри|сборник|assorti|"
    r"mix|playlist|nonstop|non-stop|best\s*of|top\s*\d+)\b",
    re.IGNORECASE,
)

# Foydalanuvchi tiliga qarab mintaqaviy ro'yxat
CHART_QUERIES: dict[str, dict[str, list[str]]] = {
    "uz": {
        "top": [
            "eng mashhur o'zbek qo'shiqlari",
            "o'zbek xit qo'shiqlar",
            "o'zbek estrada xit klip",
        ],
        "new": [
            "o'zbek yangi qo'shiqlar",
            "o'zbek premyera klip",
            "o'zbek trend qo'shiq",
        ],
    },
    "ru": {
        "top": [
            "самые популярные песни",
            "русские хиты все времена",
            "лучшие песни хиты",
        ],
        "new": [
            "новые песни премьера",
            "новинки музыки хит",
            "тренды музыка новое",
        ],
    },
    "en": {
        "top": [
            "most popular songs all time",
            "best hit songs playlist",
            "top music hits",
        ],
        "new": [
            "new songs official video",
            "trending music new release",
            "new music this month",
        ],
    },
}


async def charts(kind: str, lang: str = "uz", limit: int = 50) -> SearchResult:
    """Tayyor ro'yxat: `kind="top"` — doimiy mashhurlar, `kind="new"` — hozirgi trend.

    Foydalanuvchi tiliga qarab mintaqaviy repertuar tanlanadi
    (o'zbekcha → O'zbekiston sanatkorlari va repperlari).
    """
    table = CHART_QUERIES.get(lang) or CHART_QUERIES["uz"]
    queries = table.get(kind) or table["top"]
    # trend uchun — shu oyda chiqqan va ko'p ko'rilgan; top uchun — umuman ko'p ko'rilgan
    sp = _SP_MONTH_BY_VIEWS if kind == "new" else _SP_BY_VIEWS
    per_query = limit // len(queries) + 8

    async def fetch(q: str, use_sp: str | None) -> list[Track]:
        with contextlib.suppress(Exception):
            return await _youtube(q, per_query, use_sp)
        return []

    batches = [b for b in await asyncio.gather(*(fetch(q, sp) for q in queries)) if b]

    # trend uchun shu oy natijalarini shu yil bilan ham to'ldiramiz
    if kind == "new":
        batches += [b for b in await asyncio.gather(*(fetch(q, _SP_YEAR_BY_VIEWS) for q in queries)) if b]

    # filtr umuman ishlamasa — oddiy qidiruvga qaytamiz
    if not batches:
        batches = [b for b in await asyncio.gather(*(fetch(q, None) for q in queries)) if b]
    if not batches:
        return SearchResult(query=kind, artist="", tracks=[], main_count=0, title=kind)

    batches = [[tr for tr in b if not _CHART_NOISE.search(f"{tr.title} {tr.artist}")] for b in batches]
    batches = [b for b in batches if b]
    if not batches:
        return SearchResult(query=kind, artist="", tracks=[], main_count=0, title=kind)

    if kind == "new":
        # Barcha nomzodlar allaqachon "yangi" (sana filtri) — endi eng ko'p
        # ko'rilganlari yuqoriga chiqadi. Kichik havaskor yuklamalar kesiladi.
        pool = [tr for batch in batches for tr in batch]
        strong = [tr for tr in pool if tr.views >= _TREND_MIN_VIEWS]
        pool = strong if len(strong) >= 12 else pool
        pool.sort(key=lambda t: t.views, reverse=True)
    else:
        # YouTube har bir so'rov ichida allaqachon ko'rishlar bo'yicha saralab beradi,
        # shuning uchun umumiy qayta saralash o'rniga so'rovlarni navbat bilan aralashtiramiz —
        # shunda mintaqaviy repertuar saqlanadi va begona xitlar ro'yxatni egallab olmaydi.
        pool = []
        for row in range(max(len(b) for b in batches)):
            for batch in batches:
                if row < len(batch):
                    pool.append(batch[row])

    tracks = _dedupe(pool, limit)
    return SearchResult(query=kind, artist="", tracks=tracks, main_count=0, title=kind)


# ──────────────────────── Shazam orqali aniqlash ────────────────────

def shazam_available() -> bool:
    try:
        import shazamio  # noqa: F401
        return True
    except Exception:
        return False


async def recognize(audio_path: Path) -> Track | None:
    """Audio fayldan qo'shiqni aniqlaydi (Shazam)."""
    try:
        from shazamio import Shazam
    except Exception:
        return None

    shazam = Shazam()
    data = None
    for attempt in ("recognize", "recognize_song"):
        fn = getattr(shazam, attempt, None)
        if fn is None:
            continue
        try:
            data = await fn(str(audio_path))
            break
        except Exception:
            data = None
    if not data:
        return None

    track = (data or {}).get("track") or {}
    title = _clean(track.get("title"))
    if not title:
        return None

    artwork = ""
    images = track.get("images") or {}
    artwork = images.get("coverarthq") or images.get("coverart") or ""

    return Track(
        title=title,
        artist=_clean(track.get("subtitle")),
        artwork=artwork,
        source="Shazam",
    )


# ──────────────────────────── rasmdan OCR ───────────────────────────

def ocr_available() -> bool:
    try:
        import pytesseract  # noqa: F401
        from PIL import Image  # noqa: F401
    except Exception:
        return False
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def _ocr_sync(path: Path) -> str:
    import pytesseract
    from PIL import Image, ImageEnhance, ImageOps

    img = Image.open(path).convert("L")
    img = ImageOps.autocontrast(img)
    img = ImageEnhance.Sharpness(img).enhance(2.0)
    if max(img.size) < 1000:  # kichik skrinshotlarni kattalashtiramiz
        scale = 1000 / max(img.size)
        img = img.resize((int(img.width * scale), int(img.height * scale)))
    return pytesseract.image_to_string(img, lang="eng")


async def ocr_text(path: Path) -> str:
    """Rasmdagi matnni o'qiydi va qidiruvga yaroqli qatorni qaytaradi."""
    if not ocr_available():
        return ""
    with contextlib.suppress(Exception):
        raw = await asyncio.to_thread(_ocr_sync, path)
        lines = [_clean(ln) for ln in (raw or "").splitlines()]
        lines = [ln for ln in lines if len(ln) >= 3 and re.search(r"[A-Za-z]", ln)]
        if not lines:
            return ""
        # eng "ma'noli" 2 qatorni birlashtiramiz (odatda nom + ijrochi)
        lines.sort(key=len, reverse=True)
        return _clean(" ".join(lines[:2]))[:120]
    return ""
