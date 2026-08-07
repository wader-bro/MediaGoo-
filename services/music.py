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
# Apple Music'ning mamlakat bo'yicha jonli chartlari (kalitsiz, ochiq)
APPLE_RSS = "https://rss.applemarketingtools.com/api/v2/{cc}/music/most-played/{n}/songs.json"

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
    region: str = ""       # trend ro'yxatida — qaysi mamlakat/mintaqa
    flag: str = ""         # o'sha mintaqa bayrog'i (ro'yxatda ko'rsatiladi)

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
    # «Kevotti | Кевотти | Yangi O'zbek Qo'shig'i» — vertikal chiziqdan keyingi
    # qismlar deyarli har doim bezak: takroriy nom, tavsif, kanal shiori.
    if "|" in s:
        head = _clean(s.split("|", 1)[0])
        if len(head) >= 5:
            s = head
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
_SP_BY_VIEWS = "CAMSAhAB"               # ko'rishlar bo'yicha, vaqt cheklovisiz → TOP
_SP_WEEK_BY_VIEWS = "CAMSBAgDEAE%3D"    # shu hafta + ko'rishlar bo'yicha       → TREND
_SP_MONTH_BY_VIEWS = "CAMSBAgEEAE%3D"   # shu oy + ko'rishlar bo'yicha          → zaxira

# Trend ro'yxatida havaskor yuklamalarni kesish chegarasi.
# Shu hafta chiqqan qo'shiq uchun 60 ming ko'rish — allaqachon "trend" belgisi.
_TREND_MIN_VIEWS = 60_000

# Ro'yxatlarga tushmasligi kerak bo'lgan kontent: to'plamlar, karaoke, AI-kaverlar,
# shuningdek musiqa bo'lmagan mashhur videolar (treyler, reaksiya, podkast…).
_CHART_NOISE = re.compile(
    r"\b(ai\s*[-_]?\s*cover|ai\s*mus|fanmade|karaoke|minus|instrumental|"
    r"to'?plam\w*|hitlar\w*|termasi|popurri|попурри|сборник|assorti|"
    r"mix|playlist|nonstop|non-stop|best\s*of|top\s*\d+|"
    r"trailer|treyler|трейлер|teaser|tizer|тизер|"
    r"reaction|reacts?|reaksiya|реакция|"
    r"podcast|podkast|подкаст|interview|интервью|intervyu|"
    r"vlog|влог|obzor|обзор|review|tutorial|dars|урок|"
    r"asmr|shorts|compilation|попурри|full\s*album|audio\s*book|"
    r"epizod|episode|serial|сериал|film|фильм|kino)\b",
    re.IGNORECASE,
)

# ── Mintaqalar: trend ro'yxati butun dunyo bo'ylab yig'iladi ────────
#
# Ikki manba birlashtiriladi:
#   • `cc`  — Apple Music'ning o'sha davlatdagi jonli charti (haqiqiy hozirgi top).
#   • `new` — YouTube'da o'sha til/mintaqadagi shu hafta chiqqan klip-premyeralar.
# Apple chartida mahalliy o'zbek musiqasi yo'q, YouTube esa uni yaxshi ko'rsatadi —
# shuning uchun ikkalasi ham kerak.
REGIONS: dict[str, dict[str, object]] = {
    "uz": {
        "flag": "🇺🇿",
        "cc": "uz",
        "new": [
            "o'zbek yangi qo'shiqlar premyera",
            "o'zbek trend qo'shiq yangi klip",
            "uzbek rap yangi trek",
            "phonk music drift phonk",
        ],
        "top": [
            "eng mashhur o'zbek qo'shiqlari",
            "o'zbek xit qo'shiqlar",
            "o'zbek estrada xit klip",
            "phonk music brazilian phonk",
        ],
    },
    "ru": {
        "flag": "🇷🇺",
        "cc": "ru",
        "new": [
            "новые песни премьера клип",
            "новинки музыки тренд",
            "русский рэп новый трек",
            "фонк музыка drift phonk",
        ],
        "top": [
            "самые популярные песни",
            "русские хиты все времена",
            "лучшие песни хиты",
            "фонк музыка phonk",
        ],
    },
    "en": {
        "flag": "🇺🇸",
        "cc": "us",
        "new": [
            "new songs official music video",
            "trending music new release",
            "new hip hop songs this week",
            "drift phonk new music video",
        ],
        "top": [
            "most popular songs all time",
            "best hit songs playlist",
            "top music hits",
            "brazilian phonk music video",
        ],
    },
    "gb": {
        "flag": "🇬🇧",
        "cc": "gb",
        "new": ["new uk songs official video", "uk phonk music video"],
        "top": ["best british songs all time", "phonk music hits"],
    },
    "tr": {
        "flag": "🇹🇷",
        "cc": "tr",
        "new": ["türkçe yeni şarkı klip", "phonk müzik"],
        "top": ["en çok dinlenen türkçe şarkılar", "phonk müzik"],
    },
    "kz": {
        "flag": "🇰🇿",
        "cc": "kz",
        "new": ["қазақша жаңа әндер клип", "фонк музыка"],
        "top": ["қазақша хит әндер", "phonk music"],
    },
    "kr": {
        "flag": "🇰🇷",
        "cc": "kr",
        "new": ["kpop new release official mv"],
        "top": ["kpop best songs all time"],
    },
    "es": {
        "flag": "🇪🇸",
        "cc": "es",
        "new": ["música nueva estreno video oficial", "phonk música"],
        "top": ["canciones mas populares de todos los tiempos", "phonk music"],
    },
    "in": {
        "flag": "🇮🇳",
        "cc": "in",
        "new": ["new hindi song official video"],
        "top": ["best hindi songs all time"],
    },
    "ar": {
        "flag": "🇸🇦",
        "cc": "sa",
        "new": ["اغاني جديدة كليب"],
        "top": ["اشهر الاغاني العربية"],
    },
    "az": {
        "flag": "🇦🇿",
        "cc": "az",
        "new": ["yeni azeri mahnilar klip", "phonk music"],
        "top": ["en meshur azeri mahnilar", "фонк музыка"],
    },
    "de": {
        "flag": "🇩🇪",
        "cc": "de",
        "new": ["neue deutsche lieder musikvideo", "phonk musik"],
        "top": ["beste deutsche songs", "phonk music"],
    },
    "br": {
        "flag": "🇧🇷",
        "cc": "br",
        "new": [
            "música nova clipe oficial brasil",
            "brazilian phonk new",
            "phonk brasileiro clipe",
        ],
        "top": [
            "melhores músicas brasileiras",
            "brazilian phonk music",
            "phonk brasileiro hits",
        ],
    },
    "jp": {
        "flag": "🇯🇵",
        "cc": "jp",
        "new": ["新曲 mv 公式", "jpop new release official"],
        "top": ["人気 日本の歌", "best jpop songs all time"],
    },
    "fr": {
        "flag": "🇫🇷",
        "cc": "fr",
        "new": ["nouveauté musique clip officiel", "phonk musique"],
        "top": ["chansons les plus populaires", "phonk music"],
    },
    "it": {
        "flag": "🇮🇹",
        "cc": "it",
        "new": ["nuove canzoni video ufficiale"],
        "top": ["canzoni italiane più famose"],
    },
    "mx": {
        "flag": "🇲🇽",
        "cc": "mx",
        "new": ["música nueva mexico video oficial", "phonk música"],
        "top": ["canciones mexicanas más populares", "phonk music"],
    },
    "pl": {
        "flag": "🇵🇱",
        "cc": "pl",
        "new": ["nowe polskie piosenki teledysk", "phonk muzyka"],
        "top": ["najpopularniejsze polskie piosenki", "phonk music"],
    },
    "ua": {
        "flag": "🇺🇦",
        "cc": "ua",
        "new": ["нові українські пісні кліп", "фонк музика"],
        "top": ["найпопулярніші українські пісні", "фонк музика"],
    },
    "id": {
        "flag": "🇮🇩",
        "cc": "id",
        "new": ["lagu baru indonesia video resmi", "phonk music"],
        "top": ["lagu indonesia terpopuler", "phonk music"],
    },
    "ca": {
        "flag": "🇨🇦",
        "cc": "ca",
        "new": ["new canadian songs official video"],
        "top": ["best canadian songs all time", "phonk music"],
    },
    "au": {
        "flag": "🇦🇺",
        "cc": "au",
        "new": ["new australian songs official video"],
        "top": ["best australian songs all time", "phonk music"],
    },
}

# Trend / Top ro'yxatida asosiy o'rinni egallaydigan mintaqalar (qolganlari to'ldiruvchi)
_CORE_REGIONS = ("uz", "ru", "en", "br")

# YouTube klip-premyeralari qo'shimcha qiymat beradigan mintaqalar.
# Qolganlari uchun Apple charti yetarli — bu qidiruvni ancha tezlashtiradi.
# `br` — brazilian phonk asosan YouTube orqali topiladi.
_YT_TREND_REGIONS = ("uz", "ru", "kz", "az", "br", "en")
_YT_TOP_REGIONS = ("uz", "ru", "en", "br", "kz", "az", "tr")

# Ro'yxatlar sekin yig'iladi (o'nlab YouTube so'rovi) — yarim soat keshda turadi.
_CHART_TTL = 30 * 60
_chart_cache: dict[tuple[str, str], tuple[float, SearchResult]] = {}
_chart_locks: dict[tuple[str, str], asyncio.Lock] = {}


def _region_of(lang: str) -> str:
    return lang if lang in REGIONS else "uz"


def _queries(region: str, kind: str) -> list[str]:
    table = REGIONS[region]
    return list(table.get(kind) or table["top"])  # type: ignore[arg-type]


async def _fetch(region: str, query: str, per: int, sp: str | None) -> tuple[str, list[Track]]:
    """Bitta so'rov: mintaqa belgisi bilan birga qaytaradi."""
    with contextlib.suppress(Exception):
        tracks = await _youtube(query, per, sp)
        flag = str(REGIONS[region]["flag"])
        for tr in tracks:
            tr.region, tr.flag = region, flag
        return region, [tr for tr in tracks if not _CHART_NOISE.search(f"{tr.title} {tr.artist}")]
    return region, []


def _interleave(by_region: dict[str, list[Track]], order: list[str], weights: dict[str, int]) -> list[Track]:
    """Mintaqalarni navbat bilan aralashtiradi — hech biri ro'yxatni egallab olmaydi."""
    idx = {r: 0 for r in order}
    pool: list[Track] = []
    while True:
        moved = False
        for r in order:
            items = by_region.get(r) or []
            for _ in range(weights.get(r, 1)):
                if idx[r] < len(items):
                    pool.append(items[idx[r]])
                    idx[r] += 1
                    moved = True
        if not moved:
            return pool


async def _apple_chart(session: aiohttp.ClientSession, region: str, limit: int = 25) -> tuple[str, list[Track]]:
    """Apple Music'ning shu davlatdagi hozirgi «eng ko'p tinglanadigan» charti."""
    cc = str(REGIONS[region].get("cc") or "")
    if not cc:
        return region, []
    flag = str(REGIONS[region]["flag"])
    out: list[Track] = []
    with contextlib.suppress(Exception):
        async with session.get(APPLE_RSS.format(cc=cc, n=limit)) as r:
            if r.status != 200:
                return region, []
            data = await r.json(content_type=None)
        for it in ((data.get("feed") or {}).get("results") or []):
            title = _clean(it.get("name"))
            if not title:
                continue
            out.append(
                Track(
                    title=title,
                    artist=_clean(it.get("artistName")),
                    artwork=(it.get("artworkUrl100") or "").replace("100x100", "400x400"),
                    source="Apple Music",
                    region=region,
                    flag=flag,
                )
            )
    return region, [tr for tr in out if not _CHART_NOISE.search(f"{tr.title} {tr.artist}")]


async def _youtube_trend(order: list[str], local: str, per: int) -> dict[str, list[Track]]:
    """YouTube: shu hafta chiqqan va eng ko'p ko'rilayotgan klip-premyeralar."""
    jobs: list[tuple[str, str]] = []
    for region in order:
        if region != local and region not in _YT_TREND_REGIONS:
            continue
        take = 3 if region == local else 1
        jobs += [(region, q) for q in _queries(region, "new")[:take]]
    if not jobs:
        return {}

    async def gather(sp: str | None) -> list[tuple[str, list[Track]]]:
        return list(await asyncio.gather(*(_fetch(r, q, per, sp) for r, q in jobs)))

    rows = await gather(_SP_WEEK_BY_VIEWS)
    # Shu hafta kam natija bergan bo'lsa — oxirgi oy bilan to'ldiramiz
    if sum(len(t) for _, t in rows) < len(jobs) * 6:
        rows += await gather(_SP_MONTH_BY_VIEWS)
    if not any(t for _, t in rows):
        rows = await gather(None)

    by_region: dict[str, list[Track]] = {}
    for region, tracks in rows:
        by_region.setdefault(region, []).extend(tracks)

    for region, tracks in by_region.items():
        tracks = _dedupe(tracks, len(tracks))
        # Havaskor yuklamalar kesiladi: chegara natijaga qarab yumshaydi,
        # lekin butunlay olib tashlanmaydi — trendda bir necha ming ko'rishli
        # tasodifiy yuklama turmasligi kerak (chart bo'shligini Apple to'ldiradi).
        floors = (_TREND_MIN_VIEWS, _TREND_MIN_VIEWS // 4, _TREND_MIN_VIEWS // 12)
        for floor in floors:
            strong = [tr for tr in tracks if tr.views >= floor]
            if len(strong) >= 6 or floor == floors[-1]:
                tracks = strong
                break
        tracks.sort(key=lambda t: t.views, reverse=True)
        by_region[region] = tracks
    return by_region


def _zip_sources(first: list[Track], second: list[Track]) -> list[Track]:
    """Mintaqa ichida ikki manba (chart va YouTube) navbat bilan qo'yiladi."""
    out: list[Track] = []
    for a, b in zip(first, second):
        out += [a, b]
    n = min(len(first), len(second))
    return out + first[n:] + second[n:]


async def _world_trend(local: str, limit: int) -> list[Track]:
    """Hozirgi trend: foydalanuvchi mintaqasi + butun dunyo yangiliklari.

    Har bir davlat uchun Apple Music'ning jonli charti va o'sha tildagi
    YouTube premyeralari olinadi; ro'yxat navbat bilan aralashtiriladi —
    shuning uchun o'zbek, rus, ingliz va boshqa davlatlarning yangi
    qo'shiqlari bitta ro'yxatda birga chiqadi.
    """
    order = [local] + [r for r in REGIONS if r != local]
    per = max(14, limit // 3)

    async def apple_all() -> dict[str, list[Track]]:
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            rows = await asyncio.gather(*(_apple_chart(session, r) for r in order))
        return {region: tracks for region, tracks in rows if tracks}

    apple, youtube = await asyncio.gather(apple_all(), _youtube_trend(order, local, per))

    by_region: dict[str, list[Track]] = {}
    for region in order:
        a, y = apple.get(region) or [], youtube.get(region) or []
        # O'z mintaqasida YouTube premyeralari birinchi: Apple charti mahalliy
        # (masalan o'zbekcha) musiqani deyarli ko'rsatmaydi, YouTube esa ko'rsatadi.
        merged = _zip_sources(y, a) if region == local else _zip_sources(a, y)
        if merged:
            by_region[region] = merged

    order = [r for r in order if by_region.get(r)]
    weights = {r: (3 if r == local else (2 if r in _CORE_REGIONS else 1)) for r in order}
    return _interleave(by_region, order, weights)


async def _country_trend(region: str, limit: int) -> list[Track]:
    """Bitta davlatning hozirgi trendi: Apple charti + o'sha tildagi YouTube premyeralari."""
    per = max(14, limit // 2)

    async def apple_one() -> list[Track]:
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            _, tracks = await _apple_chart(session, region, limit)
        return tracks

    apple, youtube = await asyncio.gather(
        apple_one(), _youtube_trend([region], region, per)
    )
    return _zip_sources(youtube.get(region) or [], apple)


async def _youtube_top(order: list[str], local: str, per: int) -> dict[str, list[Track]]:
    """YouTube: barcha davrlarning eng ko'p ko'rilgan kliplari (shu jumladan phonk)."""
    jobs: list[tuple[str, str]] = []
    for region in order:
        if region != local and region not in _YT_TOP_REGIONS:
            continue
        take = 3 if region == local else 2
        jobs += [(region, q) for q in _queries(region, "top")[:take]]
    if not jobs:
        return {}

    rows = list(await asyncio.gather(*(_fetch(r, q, per, _SP_BY_VIEWS) for r, q in jobs)))
    if not any(t for _, t in rows):
        rows = list(await asyncio.gather(*(_fetch(r, q, per, None) for r, q in jobs)))

    by_region: dict[str, list[Track]] = {}
    for region, tracks in rows:
        by_region.setdefault(region, []).extend(tracks)
    for region, tracks in by_region.items():
        tracks = _dedupe(tracks, len(tracks))
        tracks.sort(key=lambda t: t.views, reverse=True)
        by_region[region] = tracks
    return by_region


async def _country_top(region: str, limit: int) -> list[Track]:
    """Bitta davlatning eng mashhur qo'shiqlari: Apple charti + YouTube xitlari (phonk ham)."""
    per = max(14, limit // 2)

    async def apple_one() -> list[Track]:
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            _, tracks = await _apple_chart(session, region, limit)
        return tracks

    apple, youtube = await asyncio.gather(
        apple_one(), _youtube_top([region], region, per)
    )
    # Apple — haqiqiy chart; YouTube — mahalliy xitlar + phonk kliplari
    return _zip_sources(apple, youtube.get(region) or [])


async def _world_top(local: str, limit: int) -> list[Track]:
    """Dunyo bo'ylab eng mashhurlar: har bir davlat Apple charti + YouTube xitlari."""
    order = [local] + [r for r in REGIONS if r != local]
    per = max(12, limit // 3)

    async def apple_all() -> dict[str, list[Track]]:
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            rows = await asyncio.gather(*(_apple_chart(session, r) for r in order))
        return {region: tracks for region, tracks in rows if tracks}

    apple, youtube = await asyncio.gather(apple_all(), _youtube_top(order, local, per))

    by_region: dict[str, list[Track]] = {}
    for region in order:
        a, y = apple.get(region) or [], youtube.get(region) or []
        merged = _zip_sources(y, a) if region == local else _zip_sources(a, y)
        if merged:
            by_region[region] = merged

    order = [r for r in order if by_region.get(r)]
    weights = {r: (3 if r == local else (2 if r in _CORE_REGIONS else 1)) for r in order}
    return _interleave(by_region, order, weights)


async def _regional_top(local: str, limit: int) -> list[Track]:
    """Barcha davrlarning xitlari — foydalanuvchi mintaqasi repertuari bo'yicha."""
    return await _country_top(local, limit)


async def charts(kind: str, lang: str = "uz", limit: int = 50, *, country: str = "") -> SearchResult:
    """Tayyor ro'yxat.

    • `kind="top"` — eng mashhurlar:
        · `country=""`      → dunyo bo'ylab aralash ro'yxat;
        · `country="ru"` va h.k. → faqat o'sha davlatning xitlari.
    • `kind="new"` — hozirgi trend:
        · `country=""`      → dunyo bo'ylab aralash ro'yxat;
        · `country="ru"` va h.k. → faqat o'sha davlatning trendi.

    Natija yarim soat keshlanadi — takroriy bosishda darhol ochiladi.
    """
    local = _region_of(lang)
    country = country if country in REGIONS else ""
    key = (f"{kind}:{country}" if country else kind, local if not country else country)

    cached = _chart_cache.get(key)
    if cached and (asyncio.get_running_loop().time() - cached[0]) < _CHART_TTL:
        return cached[1]

    lock = _chart_locks.setdefault(key, asyncio.Lock())
    async with lock:
        # Kutib turgan ikkinchi so'rov — endi keshdan oladi
        cached = _chart_cache.get(key)
        now = asyncio.get_running_loop().time()
        if cached and (now - cached[0]) < _CHART_TTL:
            return cached[1]

        if kind == "new" and country:
            pool = await _country_trend(country, limit)
        elif kind == "new":
            pool = await _world_trend(local, limit)
        elif kind == "top" and country:
            pool = await _country_top(country, limit)
        else:
            pool = await _world_top(local, limit)

        tracks = _dedupe(pool, limit)
        result = SearchResult(
            query=kind,
            artist="",
            tracks=tracks,
            main_count=0,
            title=f"{kind}:{country}" if country else kind,
        )
        if tracks:
            _chart_cache[key] = (now, result)
        return result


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
