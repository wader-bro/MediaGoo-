"""
MediaGo — brend assetlarini yaratish (logo + kirish animatsiyasi).

Ishlatish:
    python tools/make_assets.py

Natija:
    assets/logo.png       — 1024×1024 zamonaviy logotip
    assets/logo_wide.png  — 1200×630 banner (kanal/sayt uchun)
    assets/icon.png       — 512×512 dumaloq ikonka (BotFather uchun)
    assets/intro.gif      — /start bosilganda ko'rsatiladigan animatsiya
"""
from __future__ import annotations

import contextlib
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

# ─────────────────────────── brend ranglari ─────────────────────────
VIOLET = (124, 58, 237)
MAGENTA = (236, 72, 153)
CYAN = (34, 211, 238)
INDIGO = (79, 70, 229)
INK = (11, 10, 25)

STOPS = [VIOLET, MAGENTA, INDIGO, CYAN]

FONT_CANDIDATES = [
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/seguibl.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
FONT_LIGHT = [
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    for path in (FONT_CANDIDATES if bold else FONT_LIGHT):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default(size)


# ─────────────────────────── yordamchilar ───────────────────────────

def _mix(a: tuple[int, int, int], b: tuple[int, int, int], k: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))  # type: ignore[return-value]


def _stop_color(pos: float) -> tuple[int, int, int]:
    """0..1 → to'rt rangli aylanma gradient."""
    pos = pos % 1.0
    seg = pos * len(STOPS)
    i = int(seg) % len(STOPS)
    return _mix(STOPS[i], STOPS[(i + 1) % len(STOPS)], seg - int(seg))


def gradient(size: tuple[int, int], phase: float = 0.0, angle: float = 0.65) -> Image.Image:
    """Diagonal aylanma gradient (kichik rasmda hisoblanib, kattalashtiriladi)."""
    w, h = 72, max(8, int(72 * size[1] / size[0]))
    small = Image.new("RGB", (w, h))
    px = small.load()
    for y in range(h):
        for x in range(w):
            pos = (x / w) * angle + (y / h) * (1 - angle) + phase
            px[x, y] = _stop_color(pos)
    return small.resize(size, Image.BICUBIC)


def add_glow(base: Image.Image, layer: Image.Image, pos: tuple[int, int], radius: int, strength: float = 0.9) -> None:
    """`layer` atrofiga yumshoq oq nur qo'shadi (kvadrat chekka hosil qilmasdan)."""
    pad = radius * 3
    canvas = Image.new("RGBA", (layer.width + pad * 2, layer.height + pad * 2), (0, 0, 0, 0))
    canvas.alpha_composite(layer, (pad, pad))
    alpha = canvas.split()[-1].filter(ImageFilter.GaussianBlur(radius))
    alpha = alpha.point(lambda v: int(v * strength))
    halo = Image.new("RGBA", canvas.size, (255, 255, 255, 0))
    halo.putalpha(alpha)
    base.alpha_composite(halo, (pos[0] - pad, pos[1] - pad))


def play_mark(size: int, phase: float = 0.0, *, ring: bool = True) -> Image.Image:
    """MediaGo belgisi: aylana + play uchburchagi + orbitadagi nuqtalar."""
    S = size * 4  # supersampling
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2

    if ring:
        pad = S * 0.06
        d.ellipse([pad, pad, S - pad, S - pad], outline=(255, 255, 255, 235), width=int(S * 0.045))

    # play uchburchagi — burchaklari yumaloq (ichkariga siljitib, qalin chiziq bilan aylantiramiz)
    r = S * 0.235
    corner = S * 0.032
    cx = c + S * 0.020
    pts = []
    for k in range(3):
        a = math.radians(k * 120)  # o'ngga qaragan uchburchak
        vx, vy = cx + r * math.cos(a), c + r * math.sin(a)
        # uchni markazga qarab `corner` ga siljitamiz
        dx, dy = cx - vx, c - vy
        norm = math.hypot(dx, dy) or 1
        pts.append((vx + dx / norm * corner * 1.9, vy + dy / norm * corner * 1.9))
    d.polygon(pts, fill=(255, 255, 255, 245))
    d.line(pts + [pts[0], pts[1]], fill=(255, 255, 255, 245), width=int(corner * 2), joint="curve")

    # orbitadagi nuqtalar — "Go" harakati
    orbit = S * 0.5 - S * 0.06
    for k in range(3):
        a = math.radians(phase * 360 + k * 120)
        x = c + orbit * math.cos(a)
        y = c + orbit * math.sin(a)
        rr = S * (0.030 + 0.012 * math.sin(math.radians(phase * 720 + k * 120)))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255, 255))

    return img.resize((size, size), Image.LANCZOS)


def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    m = Image.new("L", (size[0] * 2, size[1] * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] * 2, size[1] * 2], radius * 2, fill=255)
    return m.resize(size, Image.LANCZOS)


def equalizer(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], phase: float, bars: int = 13) -> None:
    """Musiqa ustunchalari (animatsiya uchun)."""
    x0, y0, x1, y1 = box
    w = (x1 - x0) / (bars * 1.7)
    for i in range(bars):
        k = 0.5 + 0.5 * math.sin(phase * math.tau * 1.4 + i * 0.65)
        h = (y1 - y0) * (0.18 + 0.82 * k)
        x = x0 + i * (x1 - x0) / bars
        draw.rounded_rectangle(
            [x, y1 - h, x + w, y1],
            radius=int(w / 2),
            fill=(255, 255, 255, int(120 + 110 * k)),
        )


# ─────────────────────────────── logo ───────────────────────────────

def build_logo(size: int = 1024) -> Image.Image:
    img = gradient((size, size), phase=0.05).convert("RGBA")

    # yumshoq yorug'lik dog'lari
    haze = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    hd = ImageDraw.Draw(haze)
    hd.ellipse([-size * 0.2, -size * 0.25, size * 0.55, size * 0.45], fill=(255, 255, 255, 46))
    hd.ellipse([size * 0.55, size * 0.6, size * 1.25, size * 1.3], fill=(0, 0, 0, 54))
    img = Image.alpha_composite(img, haze.filter(ImageFilter.GaussianBlur(size * 0.09)))

    mark = play_mark(int(size * 0.42), phase=0.12)
    mx, my = int(size * 0.29), int(size * 0.155)
    add_glow(img, mark, (mx, my), radius=int(size * 0.022), strength=0.75)
    img.alpha_composite(mark, (mx, my))

    d = ImageDraw.Draw(img)
    f_title = font(int(size * 0.155), bold=True)
    f_sub = font(int(size * 0.048), bold=False)

    title = "MediaGo"
    tw = d.textlength(title, font=f_title)
    ty = int(size * 0.635)
    d.text((size / 2 - tw / 2 + size * 0.006, ty + size * 0.008), title, font=f_title, fill=(10, 8, 30, 90))
    d.text((size / 2 - tw / 2, ty), title, font=f_title, fill=(255, 255, 255, 255))

    sub = "DOWNLOAD  ·  MUSIC  ·  CIRCLE"
    sw = d.textlength(sub, font=f_sub)
    d.text((size / 2 - sw / 2, ty + size * 0.185), sub, font=f_sub, fill=(255, 255, 255, 205))

    img.putalpha(rounded_mask((size, size), int(size * 0.22)))
    return img


def build_icon(size: int = 512) -> Image.Image:
    img = gradient((size, size), phase=0.35).convert("RGBA")
    mark = play_mark(int(size * 0.6), phase=0.2)
    pos = int(size * 0.2)
    add_glow(img, mark, (pos, pos), radius=int(size * 0.03), strength=0.7)
    img.alpha_composite(mark, (pos, pos))

    circle = Image.new("L", (size * 2, size * 2), 0)
    ImageDraw.Draw(circle).ellipse([0, 0, size * 2, size * 2], fill=255)
    img.putalpha(circle.resize((size, size), Image.LANCZOS))
    return img


def build_wide(w: int = 1200, h: int = 630) -> Image.Image:
    img = gradient((w, h), phase=0.15).convert("RGBA")
    d = ImageDraw.Draw(img)

    mark = play_mark(int(h * 0.46), phase=0.3)
    add_glow(img, mark, (int(w * 0.08), int(h * 0.27)), radius=14, strength=0.7)
    img.alpha_composite(mark, (int(w * 0.08), int(h * 0.27)))

    f_title = font(int(h * 0.19), bold=True)
    f_sub = font(int(h * 0.058), bold=False)
    x = int(w * 0.08) + int(h * 0.46) + int(w * 0.045)
    d.text((x, h * 0.32), "MediaGo", font=f_title, fill=(255, 255, 255, 255))
    d.text((x + 4, h * 0.56), "Instagram · YouTube · TikTok · Snapchat", font=f_sub, fill=(255, 255, 255, 215))
    d.text((x + 4, h * 0.66), "video · audio · rasm · doira video · nickname", font=f_sub, fill=(255, 255, 255, 175))

    equalizer(d, (int(w * 0.08), int(h * 0.80), int(w * 0.92), int(h * 0.90)), 0.3, bars=34)
    return img


# ═══════════════════════ intro — zamonaviy animatsiya ═══════════════
#
# Uslub: qorong'i «ink» fon + jonli aurora dog'lari (mesh gradient),
# markazda shishasimon (glass) karta, aylanuvchi neon halqalar,
# sarlavha bo'ylab yuguruvchi yorug'lik, gradient ekvalayzer va uchqunlar.
# Barcha harakatlar davri — bitta tsikl (p: 0→1), shuning uchun GIF uzluksiz
# takrorlanadi: «sakrash» sezilmaydi.

INTRO_TAGS = [
    ("📥", "Instagram · YouTube · TikTok"),
    ("🎬", "video · audio · rasm"),
    ("🎧", "musiqa · trend qo'shiqlar"),
    ("⭕", "doira video · nickname"),
]

EMOJI_FONTS = [
    "C:/Windows/Fonts/seguiemj.ttf",
    "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
    "/System/Library/Fonts/Apple Color Emoji.ttc",
]


def emoji_font(size: int) -> ImageFont.FreeTypeFont | None:
    """Rangli emoji shrifti. Topilmasa None — belgilar umuman chizilmaydi."""
    for path in EMOJI_FONTS:
        if Path(path).exists():
            with contextlib.suppress(OSError):
                return ImageFont.truetype(path, size)
    return None


def draw_emoji(d: ImageDraw.ImageDraw, xy: tuple[float, float], char: str,
               f: ImageFont.FreeTypeFont | None, alpha: int = 255) -> float:
    """Rangli emoji chizadi va uning kengligini qaytaradi (shrift bo'lmasa 0)."""
    if f is None:
        return 0.0
    with contextlib.suppress(Exception):
        d.text(xy, char, font=f, embedded_color=True, fill=(255, 255, 255, alpha))
        return d.textlength(char, font=f)
    return 0.0

# Uchqunlar — takrorlanadigan tasodifiylik (seed qat'iy: har yaratishda bir xil)
def _sparks(n: int = 26) -> list[tuple[float, float, float, float]]:
    import random

    rnd = random.Random(2024)
    return [
        (rnd.random(), rnd.random(), 0.35 + rnd.random() * 0.9, rnd.random())
        for _ in range(n)
    ]


SPARKS = _sparks()


def _screen(base: Image.Image, layer: Image.Image) -> Image.Image:
    return ImageChops.screen(base, layer)


def aurora(size: tuple[int, int], p: float) -> Image.Image:
    """Jonli «mesh gradient» fon: to'rtta rangli dog' sekin aylanadi."""
    S = 132
    small = Image.new("RGB", (S, S), INK)

    blobs = (
        (VIOLET, 0.26, 0.30, 0.46, 0.00),
        (MAGENTA, 0.74, 0.28, 0.42, 0.30),
        (CYAN, 0.30, 0.76, 0.40, 0.62),
        (INDIGO, 0.76, 0.74, 0.48, 0.84),
    )
    for color, bx, by, br, ph in blobs:
        a = (p + ph) * math.tau
        cx = (bx + 0.11 * math.cos(a)) * S
        cy = (by + 0.11 * math.sin(a)) * S
        r = br * S * (1.0 + 0.09 * math.sin(a * 2))
        tint = tuple(int(c * 0.82) for c in color)
        layer = Image.new("RGB", (S, S), (0, 0, 0))
        ImageDraw.Draw(layer).ellipse([cx - r, cy - r, cx + r, cy + r], fill=tint)
        small = _screen(small, layer.filter(ImageFilter.GaussianBlur(S * 0.14)))

    return small.filter(ImageFilter.GaussianBlur(1.2)).resize(size, Image.BICUBIC).convert("RGBA")


def _band(size: tuple[int, int], center: float, width: float) -> Image.Image:
    """Gorizontal yorug'lik chizig'i (maska): markazda yorqin, chetlarga so'nadi."""
    w, h = size
    row = []
    for x in range(w):
        k = (x / w - center) / max(width, 1e-3)
        row.append(int(255 * math.exp(-k * k * 4.0)))
    line = Image.new("L", (w, 1))
    line.putdata(row)
    return line.resize((w, h), Image.BILINEAR)


def glass_card(size: tuple[int, int], box: tuple[int, int, int, int], radius: int, p: float) -> Image.Image:
    """Shishasimon karta: yarim shaffof oq qatlam + chegara + yuguruvchi aks-nur."""
    w, h = size
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle(box, radius, fill=(255, 255, 255, 26))
    d.rounded_rectangle(box, radius, outline=(255, 255, 255, 70), width=2)

    # yuqori qirradagi nozik yorug'lik
    d.rounded_rectangle(
        [box[0] + 6, box[1] + 4, box[2] - 6, box[1] + radius],
        radius // 2, fill=(255, 255, 255, 16),
    )

    # diagonal aks-nur — karta ustidan sekin o'tadi
    shine = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    alpha = _band((w, h), -0.35 + p * 1.7, 0.10).rotate(18, resample=Image.BILINEAR)
    shape = Image.new("L", (w, h), 0)
    ImageDraw.Draw(shape).rounded_rectangle(box, radius, fill=255)
    shine.putalpha(ImageChops.multiply(alpha, shape).point(lambda v: int(v * 0.30)))
    return Image.alpha_composite(card, shine)


def hero_mark(size: int, p: float) -> Image.Image:
    """Belgi: qarama-qarshi aylanuvchi neon yoylar + radar to'lqinlari + play."""
    S = size * 3
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    R = S * 0.44

    # radar to'lqinlari — markazdan tarqalib so'nadi
    for k in range(2):
        tt = (p * 2 + k * 0.5) % 1.0
        rr = R * (0.52 + 0.68 * tt)
        a = int(150 * (1 - tt) ** 1.6)
        if a > 3:
            d.ellipse([c - rr, c - rr, c + rr, c + rr],
                      outline=(255, 255, 255, a), width=max(2, int(S * 0.008)))

    # tayanch halqa
    d.ellipse([c - R, c - R, c + R, c + R], outline=(255, 255, 255, 60), width=int(S * 0.016))

    # ikkita yoy — qarama-qarshi yo'nalishda aylanadi
    deg = p * 360
    d.arc([c - R, c - R, c + R, c + R], deg, deg + 110,
          fill=(255, 255, 255, 245), width=int(S * 0.030))
    r2 = R * 0.80
    d.arc([c - r2, c - r2, c + r2, c + r2], -deg + 180, -deg + 250,
          fill=(190, 240, 255, 225), width=int(S * 0.022))

    # orbitadagi nuqta va uning izi
    for k in range(6):
        a = math.radians(deg - k * 7)
        x, y = c + R * math.cos(a), c + R * math.sin(a)
        rr = S * (0.024 - k * 0.003)
        if rr <= 0:
            continue
        d.ellipse([x - rr, y - rr, x + rr, y + rr],
                  fill=(255, 255, 255, int(255 * (1 - k / 6) ** 1.4)))

    # play uchburchagi — yumaloq burchakli, nafas olgandek pulslaydi
    r = S * 0.185 * (1.0 + 0.05 * math.sin(p * math.tau))
    corner = S * 0.028
    cx = c + S * 0.016
    pts = []
    for k in range(3):
        a = math.radians(k * 120)
        vx, vy = cx + r * math.cos(a), c + r * math.sin(a)
        dx, dy = cx - vx, c - vy
        norm = math.hypot(dx, dy) or 1
        pts.append((vx + dx / norm * corner * 1.7, vy + dy / norm * corner * 1.7))
    d.polygon(pts, fill=(255, 255, 255, 250))
    d.line(pts + [pts[0], pts[1]], fill=(255, 255, 255, 250), width=int(corner * 2), joint="curve")

    return img.resize((size, size), Image.LANCZOS)


def neon_equalizer(size: tuple[int, int], box: tuple[int, int, int, int], p: float, bars: int = 17) -> Image.Image:
    """Gradient ekvalayzer + suvdagidek aks etish. Davri — aynan bitta tsikl."""
    w, h = size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    step = (x1 - x0) / bars
    bw = step * 0.56
    full = y1 - y0

    for i in range(bars):
        k = 0.5 + 0.5 * math.sin(p * math.tau * 2 + i * 0.72)
        k = k ** 1.3
        bh = full * (0.16 + 0.84 * k)
        x = x0 + i * step
        col = _stop_color(i / bars * 0.55 + p)
        col = _mix(col, (255, 255, 255), 0.45)
        d.rounded_rectangle([x, y1 - bh, x + bw, y1], radius=bw / 2,
                            fill=col + (int(170 + 85 * k),))
        # aks etish
        rh = bh * 0.34
        d.rounded_rectangle([x, y1 + 4, x + bw, y1 + 4 + rh], radius=bw / 2,
                            fill=col + (int(40 + 40 * k),))

    glow = layer.filter(ImageFilter.GaussianBlur(w * 0.012))
    return Image.alpha_composite(glow, layer)


def sparkles(size: tuple[int, int], p: float) -> Image.Image:
    """Yuqoriga suzuvchi mayda uchqunlar."""
    w, h = size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for sx, sy, speed, ph in SPARKS:
        y = ((sy - p * speed * 0.55) % 1.0) * h
        x = (sx + 0.02 * math.sin((p + ph) * math.tau)) * w
        tw = 0.5 + 0.5 * math.sin((p * 3 + ph) * math.tau)
        r = w * (0.0035 + 0.0045 * tw)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(70 + 130 * tw)))
    return Image.alpha_composite(layer.filter(ImageFilter.GaussianBlur(w * 0.006)), layer)


def vignette(size: tuple[int, int]) -> Image.Image:
    """Chetlarni qoraytiruvchi yumshoq niqob — markaz yorqinroq ko'rinadi."""
    w, h = size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).ellipse([-w * 0.28, -h * 0.28, w * 1.28, h * 1.28], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(w * 0.16)).point(lambda v: 255 - v)
    dark = Image.new("RGBA", (w, h), (4, 3, 12, 0))
    dark.putalpha(mask.point(lambda v: int(v * 0.78)))
    return dark


def build_intro(width: int = 512, height: int = 512, frames: int = 48) -> list[Image.Image]:
    """Zamonaviy kirish animatsiyasi kadrlari."""
    out: list[Image.Image] = []

    f_title = font(int(height * 0.130), bold=True)
    f_sub = font(int(height * 0.044), bold=False)
    f_badge = font(int(height * 0.034), bold=True)
    f_emoji = emoji_font(int(height * 0.040))
    f_emoji_sm = emoji_font(int(height * 0.034))

    card_box = (int(width * 0.070), int(height * 0.075), int(width * 0.930), int(height * 0.925))
    card_r = int(width * 0.090)
    vign = vignette((width, height))

    for i in range(frames):
        p = i / frames
        base = aurora((width, height), p)

        # 1) shisha karta
        base = Image.alpha_composite(base, glass_card((width, height), card_box, card_r, p))

        # 2) belgi — nur bilan
        m_size = int(height * 0.32)
        mark = hero_mark(m_size, p)
        mpos = (int(width / 2 - m_size / 2), int(height * 0.125))
        add_glow(base, mark, mpos, radius=int(width * 0.032), strength=0.60)
        base.alpha_composite(mark, mpos)

        # 3) barcha matnlar — alohida shaffof qatlamda (to'g'ri aralashishi uchun)
        ov = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)

        title = "MediaGo"
        tw = od.textlength(title, font=f_title)
        tx, ty = width / 2 - tw / 2, height * 0.462
        od.text((tx + 2, ty + 4), title, font=f_title, fill=(6, 4, 20, 120))
        od.text((tx, ty), title, font=f_title, fill=(255, 255, 255, 255))

        # aylanma taglavha — emoji + matn, pastdan suzib chiqadi va so'nadi
        idx = int(p * len(INTRO_TAGS)) % len(INTRO_TAGS)
        local = (p * len(INTRO_TAGS)) % 1.0
        fade = max(0.0, min(1.0, math.sin(local * math.pi) * 2.2))
        alpha = int(25 + 220 * fade)
        icon, text = INTRO_TAGS[idx]

        gap = width * 0.018
        icon_w = od.textlength(icon, font=f_emoji) if f_emoji else 0.0
        text_w = od.textlength(text, font=f_sub)
        total = text_w + (icon_w + gap if icon_w else 0)
        sx = width / 2 - total / 2
        sy = height * 0.652 + (1 - fade) * height * 0.018
        if icon_w:
            draw_emoji(od, (sx, sy + height * 0.002), icon, f_emoji, alpha)
            sx += icon_w + gap
        od.text((sx, sy), text, font=f_sub, fill=(255, 255, 255, alpha))

        # pastdagi «pill» tugma — sekin pulslaydi
        note = "/start"
        pulse = 0.5 + 0.5 * math.sin(p * math.tau)
        spark_w = od.textlength("✨", font=f_emoji_sm) if f_emoji_sm else 0.0
        note_w = od.textlength(note, font=f_badge)
        inner = note_w + (spark_w + gap * 0.7 if spark_w else 0)
        pad_x, pad_y = width * 0.050, height * 0.020
        bx0, bx1 = width / 2 - inner / 2 - pad_x, width / 2 + inner / 2 + pad_x
        by0 = height * 0.845
        by1 = by0 + f_badge.size + pad_y * 1.5
        od.rounded_rectangle(
            [bx0, by0, bx1, by1], radius=(by1 - by0) / 2,
            fill=(255, 255, 255, int(26 + 30 * pulse)),
            outline=(255, 255, 255, int(120 + 90 * pulse)), width=2,
        )
        nx = width / 2 - inner / 2
        ny = by0 + pad_y * 0.72
        if spark_w:
            draw_emoji(od, (nx, ny - height * 0.002), "✨", f_emoji_sm)
            nx += spark_w + gap * 0.7
        od.text((nx, ny), note, font=f_badge, fill=(255, 255, 255, 245))

        base = Image.alpha_composite(base, ov)

        # 4) sarlavha ustidan yuguruvchi yorug'lik (shine sweep)
        text_mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(text_mask).text((tx, ty), title, font=f_title, fill=255)
        sweep = Image.new("RGBA", (width, height), (255, 255, 255, 0))
        sweep.putalpha(
            ImageChops.multiply(text_mask, _band((width, height), -0.25 + p * 1.5, 0.085))
        )
        base = Image.alpha_composite(base, sweep)
        base = Image.alpha_composite(base, sweep.filter(ImageFilter.GaussianBlur(width * 0.016)))

        # 5) ekvalayzer · uchqunlar · vinyetka
        base = Image.alpha_composite(
            base,
            neon_equalizer(
                (width, height),
                (int(width * 0.215), int(height * 0.732), int(width * 0.785), int(height * 0.812)),
                p,
            ),
        )
        base = Image.alpha_composite(base, sparkles((width, height), p))
        base = Image.alpha_composite(base, vign)

        out.append(base.convert("RGB"))
    return out


# ─────────────────────────────── main ───────────────────────────────

def main() -> int:
    print("🎨 MediaGo assetlari yaratilmoqda…")

    logo = build_logo(1024)
    logo.save(ASSETS / "logo.png")
    print(f"   ✔ {ASSETS / 'logo.png'}")

    icon = build_icon(512)
    icon.save(ASSETS / "icon.png")
    print(f"   ✔ {ASSETS / 'icon.png'}")

    wide = build_wide()
    wide.convert("RGB").save(ASSETS / "logo_wide.png", quality=95)
    print(f"   ✔ {ASSETS / 'logo_wide.png'}")

    frames = build_intro()
    gif_path = ASSETS / "intro.gif"
    # Umumiy palitra — «miltillash»ni yo'qotadi va o'lchamni kichraytiradi.
    # Palitra bir nechta kadrdan yig'iladi: fon ranglari tsikl davomida o'zgaradi,
    # bitta kadr esa ularning hammasini qamrab olmaydi.
    sample = Image.new("RGB", (frames[0].width, frames[0].height * 4))
    for k in range(4):
        sample.paste(frames[k * len(frames) // 4], (0, frames[0].height * k))
    palette = sample.quantize(colors=256, method=Image.MEDIANCUT)

    gif_frames = [f.resize((384, 384), Image.LANCZOS) for f in frames]
    quantized = [f.quantize(colors=256, palette=palette, dither=Image.NONE) for f in gif_frames]
    quantized[0].save(
        gif_path,
        save_all=True,
        append_images=quantized[1:],
        duration=50,
        loop=0,
        optimize=True,
        disposal=2,
    )
    size_kb = gif_path.stat().st_size / 1024
    print(f"   ✔ {gif_path}  ({size_kb:.0f} KB, {len(frames)} kadr)")

    mp4 = build_mp4(frames)
    if mp4:
        print(f"   ✔ {mp4}  ({mp4.stat().st_size / 1024:.0f} KB)")
    else:
        print("   ⚠ ffmpeg topilmadi — intro.mp4 yaratilmadi (GIF ishlatiladi)")

    print("✅ Tayyor! assets/ papkasini tekshiring.")
    return 0


def build_mp4(frames: list[Image.Image]) -> Path | None:
    """Kadrlardan yengil mp4 tayyorlaydi — Telegram uni GIF sifatida jonli ko'rsatadi."""
    import shutil
    import subprocess
    import tempfile

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None

    out = ASSETS / "intro.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        # Tsikl 3 marta yoziladi — Telegram animatsiyani qaytarmasa ham
        # ko'rish uchun yetarli davom etadi (48 kadr × 3 ≈ 7 soniya).
        n = 0
        for _ in range(3):
            for f in frames:
                f.save(tmp_path / f"f_{n:03d}.png")
                n += 1
        cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", "20",
            "-i", str(tmp_path / "f_%03d.png"),
            "-c:v", "libx264", "-preset", "slow", "-crf", "20",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
            str(out),
        ]
        if subprocess.run(cmd, capture_output=True).returncode != 0 or not out.exists():
            return None
    return out


if __name__ == "__main__":
    sys.exit(main())
