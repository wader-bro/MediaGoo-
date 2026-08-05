"""MediaGo — nickname (taxallus) generatori.

  • styled()  — 20+ Unicode shriftda yozib beradi
  • decor()   — ramka va ramzlar bilan bezaydi
  • gaming()  — PUBG / Free Fire / CS uslubidagi klan nomlari
  • random_nicks() — noldan yangi taxalluslar
"""
from __future__ import annotations

import random
import re

# ─────────────────────── Unicode shrift xaritalari ──────────────────

def _mk(upper: int, lower: int, digits: int | None = None, extra: dict[str, str] | None = None) -> dict[str, str]:
    m: dict[str, str] = {}
    for i in range(26):
        m[chr(65 + i)] = chr(upper + i)
        m[chr(97 + i)] = chr(lower + i)
    if digits is not None:
        for i in range(10):
            m[str(i)] = chr(digits + i)
    if extra:
        m.update(extra)
    return m


_SMALL_CAPS = dict(zip(
    "abcdefghijklmnopqrstuvwxyz",
    "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘQʀꜱᴛᴜᴠᴡxʏᴢ",
))
_SMALL_CAPS.update({c.upper(): v for c, v in _SMALL_CAPS.items()})

_UPSIDE = dict(zip(
    "abcdefghijklmnopqrstuvwxyz0123456789",
    "ɐqɔpǝɟƃɥᴉɾʞlɯuodbɹsʇnʌʍxʎz0ƖᄅƐㄣϛ9ㄥ86",
))
_UPSIDE.update({c.upper(): v for c, v in _UPSIDE.items() if c.isalpha()})

_SUPER = dict(zip(
    "abcdefghijklmnopqrstuvwxyz0123456789",
    "ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖqʳˢᵗᵘᵛʷˣʸᶻ⁰¹²³⁴⁵⁶⁷⁸⁹",
))
_SUPER.update({c.upper(): v for c, v in _SUPER.items() if c.isalpha()})

_CIRCLED = _mk(0x24B6, 0x24D0, extra={str(i): chr(0x2460 + i - 1) for i in range(1, 10)} | {"0": "⓪"})
_NEG_CIRCLED = {chr(65 + i): chr(0x1F150 + i) for i in range(26)}
_NEG_CIRCLED.update({chr(97 + i): chr(0x1F150 + i) for i in range(26)})
_SQUARED = {chr(65 + i): chr(0x1F130 + i) for i in range(26)}
_SQUARED.update({chr(97 + i): chr(0x1F130 + i) for i in range(26)})
_NEG_SQUARED = {chr(65 + i): chr(0x1F170 + i) for i in range(26)}
_NEG_SQUARED.update({chr(97 + i): chr(0x1F170 + i) for i in range(26)})

_DOUBLE_EX = {
    "C": "ℂ", "H": "ℍ", "N": "ℕ", "P": "ℙ", "Q": "ℚ", "R": "ℝ", "Z": "ℤ",
}
_FRAKTUR_EX = {"C": "ℭ", "H": "ℌ", "I": "ℑ", "R": "ℜ", "Z": "ℨ"}

STYLES: list[tuple[str, dict[str, str]]] = [
    ("Bold",          _mk(0x1D400, 0x1D41A, 0x1D7CE)),
    ("Bold Italic",   _mk(0x1D468, 0x1D482)),
    ("Script",        _mk(0x1D4D0, 0x1D4EA)),
    ("Fraktur",       _mk(0x1D504, 0x1D51E, extra=_FRAKTUR_EX)),
    ("Bold Fraktur",  _mk(0x1D56C, 0x1D586)),
    ("Double Struck", _mk(0x1D538, 0x1D552, 0x1D7D8, extra=_DOUBLE_EX)),
    ("Sans",          _mk(0x1D5A0, 0x1D5BA, 0x1D7E2)),
    ("Sans Bold",     _mk(0x1D5D4, 0x1D5EE, 0x1D7EC)),
    ("Sans Italic",   _mk(0x1D608, 0x1D622)),
    ("Monospace",     _mk(0x1D670, 0x1D68A, 0x1D7F6)),
    ("Fullwidth",     _mk(0xFF21, 0xFF41, 0xFF10)),
    ("Small Caps",    _SMALL_CAPS),
    ("Superscript",   _SUPER),
    ("Circled",       _CIRCLED),
    ("Dark Circled",  _NEG_CIRCLED),
    ("Squared",       _SQUARED),
    ("Dark Squared",  _NEG_SQUARED),
]


def _apply(text: str, table: dict[str, str]) -> str:
    return "".join(table.get(ch, ch) for ch in text)


def _upside_down(text: str) -> str:
    return "".join(_UPSIDE.get(ch, ch) for ch in reversed(text))


def _combine(text: str, mark: str) -> str:
    return "".join(ch + mark for ch in text)


# ──────────────────────────── bezaklar ──────────────────────────────

DECOR_TEMPLATES = [
    "꧁༺ {n} ༻꧂",
    "「 {n} 」",
    "『 {n} 』",
    "★彡 {n} 彡★",
    "▄︻┻┳═一 {n}",
    "๖ۣۜ{n}",
    "☾ {n} ☽",
    "⫷ {n} ⫸",
    "•°¯`•• {n} ••´¯°•",
    "-ˋˏ {n} ˎˊ-",
    "✧･ﾟ {n} ･ﾟ✧",
    "彡[ {n} ]彡",
    "◤ {n} ◢",
    "⋆｡°✩ {n} ✩°｡⋆",
    "≪ {n} ≫",
    "☠︎ {n} ☠︎",
    "๛ {n} ᭄",
    "❍⃝ {n} ❍⃝",
    "⸙͎ {n} ⸙͎",
    "♛ {n} ♛",
]

GAMING_PREFIX = [
    "xX", "iAm", "Mr", "TTV", "Pro", "Dark", "Toxic", "King", "Ghost", "Sniper",
    "Legend", "Alpha", "Shadow", "Cyber", "Neo", "Void", "Zero", "Elite", "Fury", "Ninja",
]
GAMING_SUFFIX = [
    "Xx", "YT", "OP", "GG", "HD", "Pro", "King", "Boss", "X", "77", "007", "99", "2K", "Zz",
]
GAMING_SYMBOLS = ["ツ", "࿐", "亗", "彡", "乂", "™", "ᴳᵒᵈ", "ᴾᴿᴼ", "⁧⁧", "꧂", "ᶠᶠ", "ღ", "ᴹᴿ"]

WORDS_A = [
    "Dark", "Silent", "Crazy", "Royal", "Mystic", "Rapid", "Frozen", "Golden", "Wild", "Lucky",
    "Iron", "Neon", "Cosmic", "Savage", "Noble", "Turbo", "Hyper", "Lone", "Swift", "Blaze",
    "Crystal", "Phantom", "Velvet", "Thunder", "Astro", "Vivid", "Echo", "Lunar", "Solar", "Nova",
]
WORDS_B = [
    "Wolf", "Falcon", "Storm", "Blade", "Rider", "Hunter", "Ghost", "Tiger", "Dragon", "Fox",
    "Raven", "Knight", "Viper", "Panther", "Reaper", "Sniper", "Warrior", "Lion", "Hawk", "Bear",
    "Pixel", "Byte", "Wave", "Flame", "Star", "Comet", "Spirit", "Titan", "Legend", "Samurai",
]

LEET = {"a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "t": "7"}


def leetify(text: str, chance: float = 0.35) -> str:
    return "".join(LEET.get(ch.lower(), ch) if random.random() < chance else ch for ch in text)


# ────────────────────────── ochiq API ───────────────────────────────

NAME_RE = re.compile(r"^[A-Za-z0-9 _.\-]{2,20}$")


def valid_name(name: str) -> bool:
    return bool(NAME_RE.match((name or "").strip()))


def styled(name: str, count: int = 14) -> list[str]:
    """Ismni turli Unicode shriftlarda qaytaradi."""
    name = name.strip()
    out = [_apply(name, table) for _, table in STYLES]
    out.append(_upside_down(name))
    out.append(_combine(name, "̶"))   # chizib tashlangan
    out.append(_combine(name, "̲"))   # tagi chizilgan
    out.append(_combine(name, "⃗"))   # strelkali
    out.append(" ".join(name.upper()))     # keng yozuv
    seen, unique = set(), []
    for s in out:
        if s and s != name and s not in seen:
            seen.add(s)
            unique.append(s)
    return unique[:count]


def decor(name: str, count: int = 12) -> list[str]:
    """Ramzlar bilan bezatilgan variantlar."""
    name = name.strip()
    picks = random.sample(DECOR_TEMPLATES, min(count, len(DECOR_TEMPLATES)))
    fancy_tables = [t for _, t in random.sample(STYLES, min(6, len(STYLES)))]
    out: list[str] = []
    for i, tpl in enumerate(picks):
        base = _apply(name, fancy_tables[i % len(fancy_tables)]) if i % 2 else name
        out.append(tpl.format(n=base))
    return out


def gaming(name: str, count: int = 12) -> list[str]:
    """Gaming/klan uslubidagi taxalluslar."""
    name = name.strip()
    out: list[str] = []
    for _ in range(count * 2):
        pre = random.choice(GAMING_PREFIX)
        suf = random.choice(GAMING_SUFFIX)
        sym = random.choice(GAMING_SYMBOLS)
        core = random.choice([name, name.upper(), leetify(name), _apply(name, _SMALL_CAPS)])
        variant = random.choice([
            f"{pre}·{core}·{suf}",
            f"{core}{sym}",
            f"{sym}{core}{sym}",
            f"꧁{core}꧂",
            f"[{pre}]{core}",
            f"{core}⁰⁷",
            f"{pre}{core}{sym}",
            f"{core}™",
            f"࿐{core}࿐",
            f"{core}࿇{suf}",
        ])
        if variant not in out:
            out.append(variant)
        if len(out) >= count:
            break
    return out


def random_nicks(count: int = 12) -> list[str]:
    """Noldan tasodifiy taxalluslar."""
    out: list[str] = []
    while len(out) < count:
        a, b = random.choice(WORDS_A), random.choice(WORDS_B)
        shape = random.randint(0, 6)
        if shape == 0:
            nick = f"{a}{b}"
        elif shape == 1:
            nick = f"{a}_{b}{random.randint(1, 99)}"
        elif shape == 2:
            nick = f"{a}{b}{random.choice(['x', 'z', 'yt', 'tv', ''])}"
        elif shape == 3:
            nick = leetify(f"{a}{b}", 0.5)
        elif shape == 4:
            nick = _apply(f"{a}{b}", random.choice(STYLES)[1])
        elif shape == 5:
            nick = random.choice(DECOR_TEMPLATES).format(n=f"{a}{b}")
        else:
            nick = f"{random.choice(GAMING_PREFIX)}{b}{random.choice(GAMING_SUFFIX)}"
        if nick not in out:
            out.append(nick)
    return out


def as_html_list(items: list[str]) -> str:
    """Telegram uchun: har bir variant bosilganda nusxalanadi."""
    from html import escape
    return "\n".join(f"<code>{escape(x)}</code>" for x in items)
