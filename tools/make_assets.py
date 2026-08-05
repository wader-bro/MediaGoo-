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

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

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


# ───────────────────────────── intro gif ────────────────────────────

def build_intro(width: int = 420, height: int = 420, frames: int = 30) -> list[Image.Image]:
    out: list[Image.Image] = []
    f_title = font(int(height * 0.135), bold=True)
    f_sub = font(int(height * 0.052), bold=False)
    f_tag = font(int(height * 0.042), bold=False)

    for i in range(frames):
        p = i / frames
        base = gradient((width, height), phase=p).convert("RGBA")

        haze = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        hd = ImageDraw.Draw(haze)
        cx = width * (0.5 + 0.22 * math.cos(p * math.tau))
        cy = height * (0.35 + 0.15 * math.sin(p * math.tau))
        hd.ellipse([cx - width * 0.4, cy - width * 0.4, cx + width * 0.4, cy + width * 0.4],
                   fill=(255, 255, 255, 40))
        base = Image.alpha_composite(base, haze.filter(ImageFilter.GaussianBlur(46)))

        # belgi — nafas olayotgandek pulslaydi
        scale = 1.0 + 0.055 * math.sin(p * math.tau)
        m_size = int(height * 0.34 * scale)
        mark = play_mark(m_size, phase=p)
        mpos = (int(width / 2 - m_size / 2), int(height * 0.13 + (height * 0.34 - m_size) / 2))
        add_glow(base, mark, mpos, radius=13, strength=0.7)
        base.alpha_composite(mark, mpos)

        d = ImageDraw.Draw(base)

        title = "MediaGo"
        tw = d.textlength(title, font=f_title)
        ty = height * 0.55
        d.text((width / 2 - tw / 2 + 2, ty + 3), title, font=f_title, fill=(8, 6, 24, 110))
        d.text((width / 2 - tw / 2, ty), title, font=f_title, fill=(255, 255, 255, 255))

        # aylanma taglavha
        tags = [
            "Instagram · YouTube · TikTok",
            "video · audio · rasm",
            "⭕️ doira video · 🎭 nickname",
            "🎧 musiqani topib beradi",
        ]
        idx = int(p * len(tags)) % len(tags)
        local = (p * len(tags)) % 1.0
        fade = min(1.0, math.sin(local * math.pi) * 1.8)
        sub = tags[idx]
        sw = d.textlength(sub, font=f_sub)
        d.text((width / 2 - sw / 2, height * 0.685), sub, font=f_sub,
               fill=(255, 255, 255, int(60 + 175 * fade)))

        equalizer(d, (int(width * 0.18), int(height * 0.78), int(width * 0.82), int(height * 0.88)), p, bars=15)

        note = "✨ /start"
        nw = d.textlength(note, font=f_tag)
        d.text((width / 2 - nw / 2, height * 0.905), note, font=f_tag, fill=(255, 255, 255, 170))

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
    # umumiy palitra — o'lchamni sezilarli kichraytiradi va "miltillash"ni yo'qotadi
    palette = frames[0].quantize(colors=96, method=Image.MEDIANCUT)
    quantized = [f.quantize(colors=96, palette=palette, dither=Image.NONE) for f in frames]
    quantized[0].save(
        gif_path,
        save_all=True,
        append_images=quantized[1:],
        duration=80,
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
        for i, f in enumerate(frames):
            f.save(tmp_path / f"f_{i:03d}.png")
        cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", "12.5",
            "-i", str(tmp_path / "f_%03d.png"),
            "-c:v", "libx264", "-preset", "slow", "-crf", "23",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
            str(out),
        ]
        if subprocess.run(cmd, capture_output=True).returncode != 0 or not out.exists():
            return None
    return out


if __name__ == "__main__":
    sys.exit(main())
