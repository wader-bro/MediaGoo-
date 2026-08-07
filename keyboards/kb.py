"""MediaGo — barcha klaviaturalar."""
from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from core import botinfo
from core.i18n import LANGUAGES, TRANSLATIONS, t

# ─────────────────────────── til tanlash ───────────────────────────

def languages(current: str | None = None) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for code, title in LANGUAGES.items():
        mark = " ✅" if code == current else ""
        rows.append([InlineKeyboardButton(text=f"{title}{mark}", callback_data=f"lang:{code}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─────────────────────────── asosiy menyu ──────────────────────────

def main_menu(lang: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(text=t("menu_download", lang), callback_data="nav:dl"),
            InlineKeyboardButton(text=t("menu_music", lang), callback_data="nav:mu"),
        ],
        [
            InlineKeyboardButton(text=t("menu_circle", lang), callback_data="nav:ci"),
            InlineKeyboardButton(text=t("menu_nick", lang), callback_data="nav:ni"),
        ],
        [InlineKeyboardButton(text=t("menu_ref", lang), callback_data="nav:ref")],
    ]

    # Botni guruhga qo'shish — username ma'lum bo'lgandagina ko'rsatiladi
    group = botinfo.group_link()
    if group:
        rows.append([InlineKeyboardButton(text=t("menu_group", lang), url=group)])

    rows.append(
        [
            InlineKeyboardButton(text=t("menu_lang", lang), callback_data="nav:lang"),
            InlineKeyboardButton(text=t("menu_playlists", lang), callback_data="nav:pls"),
            InlineKeyboardButton(text=t("menu_about", lang), callback_data="nav:about"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def reply_menu(lang: str) -> ReplyKeyboardMarkup:
    """Doimiy pastki klaviatura — tez kirish uchun."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=t("menu_download", lang)),
                KeyboardButton(text=t("menu_music", lang)),
            ],
            [
                KeyboardButton(text=t("menu_circle", lang)),
                KeyboardButton(text=t("menu_nick", lang)),
            ],
            [
                KeyboardButton(text=t("menu_playlists", lang)),
                KeyboardButton(text=t("menu_lang", lang)),
            ],
        ],
        resize_keyboard=True,
        input_field_placeholder="MediaGo ✨",
    )


# Pastki klaviatura matnini (istalgan tildagi) kalitga aylantiradi
_MENU_KEYS = (
    "menu_download", "menu_music", "menu_circle", "menu_nick",
    "menu_lang", "menu_help", "menu_about", "menu_playlists",
)
_MENU_INDEX: dict[str, str] = {
    table[key]: key
    for table in TRANSLATIONS.values()
    for key in _MENU_KEYS
    if key in table
}


def match_menu(text: str | None) -> str | None:
    return _MENU_INDEX.get((text or "").strip())


def back_home(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home")]]
    )


def cancel_home(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="nav:cancel"),
                InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home"),
            ]
        ]
    )


# ───────────────────────────── yuklovchi ────────────────────────────

def download_formats(lang: str, token: str, used: set[str] | None = None) -> InlineKeyboardMarkup:
    """Video / Audio / Rasm tugmalari.

    MUHIM: tugmalar hech qachon yo'qolmaydi — bosilganlari ✅ bilan
    belgilanadi, lekin qayta bosilsa yana ishlaydi.
    """
    used = used or set()

    def label(key: str, kind: str) -> str:
        return t(key, lang) + (" ✅" if kind in used else "")

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=label("dl_btn_video", "video"), callback_data=f"dl:{token}:video"),
                InlineKeyboardButton(text=label("dl_btn_audio", "audio"), callback_data=f"dl:{token}:audio"),
            ],
            [
                InlineKeyboardButton(text=label("dl_btn_photo", "photo"), callback_data=f"dl:{token}:photo"),
                InlineKeyboardButton(text=label("dl_btn_info", "info"), callback_data=f"dl:{token}:info"),
            ],
            [
                InlineKeyboardButton(text=t("dl_btn_quality", lang), callback_data=f"dl:{token}:quality"),
                InlineKeyboardButton(text=t("smart_btn_circle", lang), callback_data=f"dl:{token}:circle"),
            ],
            [InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home")],
        ]
    )


def download_menu(lang: str) -> InlineKeyboardMarkup:
    """«Media yuklash» bo'limiga kirganda: media playlist + bekor qilish."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("dl_btn_mpl", lang), callback_data="nav:mpl")],
            [
                InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="nav:cancel"),
                InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home"),
            ],
        ]
    )


def save_media(lang: str, token: str, saved: bool = False) -> InlineKeyboardMarkup:
    """Yuborilgan video/rasm ostidagi «🎬 Video playlistiga yuklash» tugmasi."""
    top = (
        InlineKeyboardButton(text=f"✅ {t('mpl_saved', lang)}", callback_data="noop")
        if saved
        else InlineKeyboardButton(text=t("mpl_btn_save", lang), callback_data=f"mplsave:{token}")
    )
    return InlineKeyboardMarkup(inline_keyboard=[[top]])


def save_audio(lang: str, token: str, saved: bool = False) -> InlineKeyboardMarkup:
    """Yuborilgan audio ostidagi «🎶 Musiqa playlistiga yuklash» tugmasi."""
    top = (
        InlineKeyboardButton(text=f"✅ {t('pl_saved', lang)}", callback_data="noop")
        if saved
        else InlineKeyboardButton(text=t("mu_btn_save", lang), callback_data=f"plsave:{token}")
    )
    return InlineKeyboardMarkup(inline_keyboard=[[top]])


def save_track(lang: str, token: str, saved: bool = False) -> InlineKeyboardMarkup:
    """Musiqa bo'limida yuborilgan qo'shiq ostidagi playlist tugmasi.

    Qo'shiqlar endi playlistga **avtomatik qo'shilmaydi** — foydalanuvchi
    o'zi tanlaydi.
    """
    top = (
        InlineKeyboardButton(text=f"✅ {t('pl_saved', lang)}", callback_data="noop")
        if saved
        else InlineKeyboardButton(text=t("mu_btn_save", lang), callback_data=f"mus:{token}")
    )
    return InlineKeyboardMarkup(inline_keyboard=[[top]])


def quality_menu(lang: str, token: str, qualities: list[dict], max_bytes: int) -> InlineKeyboardMarkup:
    """Sifat tanlash. Limitdan oshadiganlar «qismlarga bo'linadi» deb belgilanadi."""
    rows: list[list[InlineKeyboardButton]] = []
    for q in qualities[:8]:
        height = int(q.get("height") or 0)
        size = int(q.get("size") or 0)
        fps = int(q.get("fps") or 0)

        name = f"{height}p" + (f"{fps}" if fps >= 50 else "")
        if size:
            name += f" · {size / 1024 / 1024:.0f} MB"
        if size and size > max_bytes:
            name += f"  ✂️{t('dl_parts_mark', lang)}"
        rows.append([InlineKeyboardButton(text=f"🎬 {name}", callback_data=f"dlq:{token}:{height}")])

    rows.append(
        [
            InlineKeyboardButton(text=t("btn_back", lang), callback_data=f"dl:{token}:back"),
            InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ────────────────────────────── musiqa ──────────────────────────────

def music_menu(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t("mu_btn_top", lang), callback_data="mupick:top"),
                InlineKeyboardButton(text=t("mu_btn_trend", lang), callback_data="mupick:new"),
            ],
            [
                InlineKeyboardButton(text=t("mu_btn_text", lang), callback_data="mu:text"),
                InlineKeyboardButton(text=t("mu_btn_voice", lang), callback_data="mu:voice"),
            ],
            [
                InlineKeyboardButton(text=t("mu_btn_video", lang), callback_data="mu:video"),
                InlineKeyboardButton(text=t("mu_btn_photo", lang), callback_data="mu:photo"),
            ],
            [InlineKeyboardButton(text=t("mu_btn_playlist", lang), callback_data="nav:pl")],
            [InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home")],
        ]
    )


def chart_countries(lang: str, kind: str) -> InlineKeyboardMarkup:
    """Top yoki Trend: davlatlar ro'yxati.

    kind="top" → eng mashhurlar; kind="new" → hozirgi trend.
    """
    from services.music import REGIONS

    world_cb = "mucw:top" if kind == "top" else "mucw:new"
    country_prefix = "mucp:" if kind == "top" else "muct:"

    rows: list[list[InlineKeyboardButton]] = [
        [InlineKeyboardButton(text=f"🌍 {t('cn_world', lang)} songs", callback_data=world_cb)]
    ]

    row: list[InlineKeyboardButton] = []
    for code, meta in REGIONS.items():
        row.append(
            InlineKeyboardButton(
                text=f"{meta['flag']} {t(f'cn_{code}', lang)} songs",
                callback_data=f"{country_prefix}{code}",
            )
        )
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    rows.append(
        [
            InlineKeyboardButton(text=t("btn_back", lang), callback_data="nav:mu"),
            InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def trend_countries(lang: str) -> InlineKeyboardMarkup:
    """Trend bo'limi: davlatlar ro'yxati."""
    return chart_countries(lang, "new")


def top_countries(lang: str) -> InlineKeyboardMarkup:
    """Top mashhur: davlatlar ro'yxati."""
    return chart_countries(lang, "top")


# ──────────────────────── playlistlar bo'limi ───────────────────────

def playlists_hub(lang: str) -> InlineKeyboardMarkup:
    """Bosh menyudagi «Playlistlar»: musiqa va video playlistlarga yo'l."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("pls_btn_music", lang), callback_data="nav:pl")],
            [InlineKeyboardButton(text=t("pls_btn_video", lang), callback_data="nav:mpl")],
            [InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home")],
        ]
    )


PER_PAGE = 8


def music_page(
    lang: str,
    token: str,
    tracks: list[dict],
    page: int,
    *,
    main_artist: str = "",
    main_count: int = 0,
    chart: str = "",
) -> InlineKeyboardMarkup:
    """Qo'shiqlar ro'yxati + «oldingi / keyingi» sahifa tugmalari.

    tracks — [{"title":…, "artist":…}, …] (asosiy ijrochi qo'shiqlari boshida).
    """
    pages = max(1, (len(tracks) + PER_PAGE - 1) // PER_PAGE)
    page = max(0, min(page, pages - 1))
    start = page * PER_PAGE
    chunk = tracks[start : start + PER_PAGE]

    rows: list[list[InlineKeyboardButton]] = []
    for offset, tr in enumerate(chunk):
        idx = start + offset
        title = tr.get("title") or "—"
        artist = tr.get("artist") or ""
        # asosiy ijrochining qo'shiqlarida ismni takrorlamaymiz — joy tejaladi
        if main_count and idx < main_count:
            label = f"{idx + 1}. {title}"
        else:
            label = f"{title} — {artist}" if artist else title
        # trend ro'yxatida qo'shiq qaysi davlatniki ekani bayroq bilan ko'rinadi
        icon = tr.get("flag") or "🎵"
        rows.append(
            [InlineKeyboardButton(text=f"{icon} {label[:58]}", callback_data=f"mut:{token}:{idx}")]
        )

    if pages > 1:
        nav = [
            InlineKeyboardButton(
                text=t("mu_prev", lang),
                callback_data=f"mup:{token}:{page - 1}" if page > 0 else "noop",
            ),
            InlineKeyboardButton(text=f"{page + 1}/{pages}", callback_data="noop"),
            InlineKeyboardButton(
                text=t("mu_next", lang),
                callback_data=f"mup:{token}:{page + 1}" if page < pages - 1 else "noop",
            ),
        ]
        rows.append(nav)

    # Davlat top/trendida — boshqa davlatni tanlash uchun tez tugma
    if chart.startswith("top"):
        rows.append(
            [InlineKeyboardButton(text=t("mu_btn_countries", lang), callback_data="mupick:top")]
        )
    elif chart.startswith("new"):
        rows.append(
            [InlineKeyboardButton(text=t("mu_btn_countries", lang), callback_data="mupick:new")]
        )

    rows.append(
        [
            InlineKeyboardButton(text=t("mu_btn_again", lang), callback_data="nav:mu"),
            InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ──────────────────────────── playlist ──────────────────────────────

def _pager(lang: str, prefix: str, page: int, pages: int) -> list[InlineKeyboardButton]:
    return [
        InlineKeyboardButton(
            text=t("mu_prev", lang),
            callback_data=f"{prefix}{page - 1}" if page > 0 else "noop",
        ),
        InlineKeyboardButton(text=f"{page + 1}/{pages}", callback_data="noop"),
        InlineKeyboardButton(
            text=t("mu_next", lang),
            callback_data=f"{prefix}{page + 1}" if page < pages - 1 else "noop",
        ),
    ]


def playlist_page(
    lang: str,
    items: list[dict],
    page: int,
    *,
    select: bool = False,
    selected: set[int] | None = None,
) -> InlineKeyboardMarkup:
    """Saqlangan qo'shiqlar.

    Oddiy holat — «qo'shiq» + «🗑». Belgilash holatida (`select=True`) har bir
    yozuv oldida ☑️/⬜️ turadi va bir necha yozuvni birdaniga o'chirish mumkin.
    """
    selected = selected or set()
    pages = max(1, (len(items) + PER_PAGE - 1) // PER_PAGE)
    page = max(0, min(page, pages - 1))
    start = page * PER_PAGE
    chunk = items[start : start + PER_PAGE]

    rows: list[list[InlineKeyboardButton]] = []
    for offset, item in enumerate(chunk):
        title = item.get("title") or "—"
        artist = item.get("artist") or ""
        label = f"{title} — {artist}" if artist else title
        if select:
            mark = "☑️" if item["id"] in selected else "⬜️"
            rows.append(
                [
                    InlineKeyboardButton(
                        text=f"{mark} {label[:48]}",
                        callback_data=f"plsx:{item['id']}:{page}",
                    )
                ]
            )
            continue
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{start + offset + 1}. {label[:46]}",
                    callback_data=f"plt:{item['id']}",
                ),
                InlineKeyboardButton(text="🗑", callback_data=f"pld:{item['id']}:{page}"),
            ]
        )

    if pages > 1:
        rows.append(_pager(lang, "plsp:" if select else "plp:", page, pages))

    if select:
        rows.append(
            [
                InlineKeyboardButton(
                    text=t("pl_btn_delete_sel", lang, n=len(selected)),
                    callback_data=f"plsdel:{page}",
                ),
                InlineKeyboardButton(
                    text=t("pl_btn_select_all", lang), callback_data=f"plsall:{page}"
                ),
            ]
        )
        rows.append(
            [InlineKeyboardButton(text=t("pl_btn_select_off", lang), callback_data=f"plsoff:{page}")]
        )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    rows.append(
        [
            InlineKeyboardButton(text=t("pl_btn_select", lang), callback_data=f"plsel:{page}"),
            InlineKeyboardButton(text=t("pl_btn_clear", lang), callback_data="plc:ask"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(text=t("mu_btn_again", lang), callback_data="nav:mu"),
            InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def playlist_empty(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("mu_btn_again", lang), callback_data="nav:mu")],
            [InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home")],
        ]
    )


def playlist_clear_confirm(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t("pl_btn_clear_yes", lang), callback_data="plc:yes"),
                InlineKeyboardButton(text=t("btn_back", lang), callback_data="nav:pl"),
            ]
        ]
    )


# ───────────────────────── media playlist ───────────────────────────

def media_playlist_page(
    lang: str,
    items: list[dict],
    page: int,
    *,
    select: bool = False,
    selected: set[int] | None = None,
) -> InlineKeyboardMarkup:
    """Saqlangan media havolalar. `select=True` — belgilab o'chirish rejimi."""
    selected = selected or set()
    pages = max(1, (len(items) + PER_PAGE - 1) // PER_PAGE)
    page = max(0, min(page, pages - 1))
    start = page * PER_PAGE
    chunk = items[start : start + PER_PAGE]

    rows: list[list[InlineKeyboardButton]] = []
    for item in chunk:
        icon = item.get("icon") or "🎬"
        title = item.get("title") or "—"
        if select:
            mark = "☑️" if item["id"] in selected else "⬜️"
            rows.append(
                [
                    InlineKeyboardButton(
                        text=f"{mark} {title[:48]}",
                        callback_data=f"mplsx:{item['id']}:{page}",
                    )
                ]
            )
            continue
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{icon} {title[:46]}",
                    callback_data=f"mplt:{item['id']}",
                ),
                InlineKeyboardButton(text="🗑", callback_data=f"mpld:{item['id']}:{page}"),
            ]
        )

    if pages > 1:
        rows.append(_pager(lang, "mplsp:" if select else "mplp:", page, pages))

    if select:
        rows.append(
            [
                InlineKeyboardButton(
                    text=t("pl_btn_delete_sel", lang, n=len(selected)),
                    callback_data=f"mplsdel:{page}",
                ),
                InlineKeyboardButton(
                    text=t("pl_btn_select_all", lang), callback_data=f"mplsall:{page}"
                ),
            ]
        )
        rows.append(
            [
                InlineKeyboardButton(
                    text=t("pl_btn_select_off", lang), callback_data=f"mplsoff:{page}"
                )
            ]
        )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    rows.append(
        [
            InlineKeyboardButton(text=t("pl_btn_select", lang), callback_data=f"mplsel:{page}"),
            InlineKeyboardButton(text=t("mpl_btn_clear", lang), callback_data="mplc:ask"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(text=t("menu_download", lang), callback_data="nav:dl"),
            InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def media_playlist_empty(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("menu_download", lang), callback_data="nav:dl")],
            [InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home")],
        ]
    )


def media_playlist_clear_confirm(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t("mpl_btn_clear_yes", lang), callback_data="mplc:yes"),
                InlineKeyboardButton(text=t("btn_back", lang), callback_data="nav:mpl"),
            ]
        ]
    )


# ──────────────────────────── doira video ───────────────────────────

def circle_styles(lang: str, token: str, used: set[str] | None = None) -> InlineKeyboardMarkup:
    used = used or set()

    def label(key: str, style: str) -> str:
        return t(key, lang) + (" ✅" if style in used else "")

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label("ci_btn_crop", "crop"), callback_data=f"ci:{token}:crop")],
            [InlineKeyboardButton(text=label("ci_btn_blur", "blur"), callback_data=f"ci:{token}:blur")],
            [InlineKeyboardButton(text=label("ci_btn_pad", "pad"), callback_data=f"ci:{token}:pad")],
            [InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home")],
        ]
    )


# ───────────────────────────── nickname ─────────────────────────────

def nick_menu(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t("ni_btn_style", lang), callback_data="ni:style"),
                InlineKeyboardButton(text=t("ni_btn_decor", lang), callback_data="ni:decor"),
            ],
            [
                InlineKeyboardButton(text=t("ni_btn_gaming", lang), callback_data="ni:gaming"),
                InlineKeyboardButton(text=t("ni_btn_random", lang), callback_data="ni:random"),
            ],
            [InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home")],
        ]
    )


def nick_result(lang: str, kind: str) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text=t("ni_btn_more", lang), callback_data=f"nir:{kind}"),
            InlineKeyboardButton(text=t("ni_btn_change", lang), callback_data=f"ni:{kind}"),
        ],
        [
            InlineKeyboardButton(text=t("ni_btn_style", lang), callback_data="ni:style"),
            InlineKeyboardButton(text=t("ni_btn_decor", lang), callback_data="ni:decor"),
        ],
        [
            InlineKeyboardButton(text=t("ni_btn_gaming", lang), callback_data="ni:gaming"),
            InlineKeyboardButton(text=t("ni_btn_random", lang), callback_data="ni:random"),
        ],
        [InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home")],
    ]
    if kind == "random":  # tasodifiy uchun "boshqa so'z" kerak emas
        rows[0] = [InlineKeyboardButton(text=t("ni_btn_more", lang), callback_data="nir:random")]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─────────────────────── "aqlli" tez tugmalar ───────────────────────

def smart_video(lang: str, token: str) -> InlineKeyboardMarkup:
    """Foydalanuvchi to'g'ridan-to'g'ri video yuborganda."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("smart_btn_circle", lang), callback_data=f"ci:{token}:crop")],
            [
                InlineKeyboardButton(text=t("smart_btn_music", lang), callback_data=f"vm:{token}"),
                InlineKeyboardButton(text=t("smart_btn_audio", lang), callback_data=f"va:{token}"),
            ],
            [InlineKeyboardButton(text=t("btn_home", lang), callback_data="nav:home")],
        ]
    )
