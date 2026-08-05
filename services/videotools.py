"""MediaGo — ffmpeg vositalari: doira video, audio ajratish, tahlil."""
from __future__ import annotations

import asyncio
import contextlib
import json
import shutil
from pathlib import Path

from config import CIRCLE_MAX_SEC, CIRCLE_SIZE, FFMPEG, FFPROBE


class FFmpegError(RuntimeError):
    pass


def ffmpeg_available() -> bool:
    return shutil.which(FFMPEG) is not None


async def _run(args: list[str]) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    out, _ = await proc.communicate()
    return proc.returncode or 0, (out or b"").decode("utf-8", "ignore")


async def probe(path: Path) -> dict:
    """Fayl haqida ma'lumot: duration, width, height, has_audio."""
    code, out = await _run(
        [FFPROBE, "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(path)]
    )
    if code != 0:
        return {}
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        return {}
    streams = data.get("streams") or []
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(data.get("format", {}).get("duration") or video.get("duration") or 0)
    return {
        "duration": duration,
        "width": int(video.get("width") or 0),
        "height": int(video.get("height") or 0),
        "has_audio": audio is not None,
        "has_video": bool(video),
    }


# ────────────────────────── doira video ─────────────────────────────

_FILTERS = {
    # to'ldirib kesish — eng tabiiy ko'rinish
    "crop": (
        f"scale={CIRCLE_SIZE}:{CIRCLE_SIZE}:force_original_aspect_ratio=increase,"
        f"crop={CIRCLE_SIZE}:{CIRCLE_SIZE},setsar=1"
    ),
    # xiralashgan fon — kadr to'liq ko'rinadi
    "blur": (
        f"[0:v]scale={CIRCLE_SIZE}:{CIRCLE_SIZE}:force_original_aspect_ratio=increase,"
        f"crop={CIRCLE_SIZE}:{CIRCLE_SIZE},boxblur=22:2,eq=brightness=-0.06[bg];"
        f"[0:v]scale={CIRCLE_SIZE}:{CIRCLE_SIZE}:force_original_aspect_ratio=decrease[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1"
    ),
    # qora fon
    "pad": (
        f"scale={CIRCLE_SIZE}:{CIRCLE_SIZE}:force_original_aspect_ratio=decrease,"
        f"pad={CIRCLE_SIZE}:{CIRCLE_SIZE}:(ow-iw)/2:(oh-ih)/2:black,setsar=1"
    ),
}


async def to_video_note(
    src: Path,
    style: str = "crop",
    *,
    start: float = 0.0,
    max_sec: int = CIRCLE_MAX_SEC,
) -> Path:
    """Videoni Telegram doira videosiga (video note) aylantiradi."""
    style = style if style in _FILTERS else "crop"
    dst = src.parent / f"{src.stem}_note_{style}.mp4"
    filt = _FILTERS[style]
    filter_flag = "-filter_complex" if style == "blur" else "-vf"

    args = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{max(0.0, start):.2f}",
        "-i", str(src),
        "-t", str(max_sec),
        filter_flag, filt,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "28",
        "-profile:v", "baseline",
        "-level", "3.1",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        "-c:a", "aac",
        "-b:a", "128k",
        "-ac", "2",
        "-ar", "44100",
        "-movflags", "+faststart",
        str(dst),
    ]
    code, log = await _run(args)
    if code != 0 or not dst.exists():
        raise FFmpegError(log.strip()[-400:] or "ffmpeg xatosi")
    return dst


# ─────────────────────── audio ajratish ─────────────────────────────

async def extract_audio(src: Path, *, seconds: int = 0, fmt: str = "mp3") -> Path:
    """Videodan audio ajratadi (seconds=0 — to'liq)."""
    dst = src.parent / f"{src.stem}_audio.{fmt}"
    args = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vn"]
    if seconds:
        args += ["-t", str(seconds)]
    if fmt == "mp3":
        args += ["-c:a", "libmp3lame", "-b:a", "192k"]
    else:
        args += ["-c:a", "pcm_s16le", "-ac", "1", "-ar", "44100"]
    args.append(str(dst))
    code, log = await _run(args)
    if code != 0 or not dst.exists():
        raise FFmpegError(log.strip()[-400:] or "audio ajratib bo'lmadi")
    return dst


async def to_recognition_wav(src: Path, *, seconds: int = 20, start: float = 0.0) -> Path:
    """Shazam uchun mono wav parcha tayyorlaydi."""
    dst = src.parent / f"{src.stem}_reco.wav"
    args = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{max(0.0, start):.2f}",
        "-i", str(src),
        "-t", str(seconds),
        "-vn", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le",
        str(dst),
    ]
    code, log = await _run(args)
    if code != 0 or not dst.exists():
        raise FFmpegError(log.strip()[-400:] or "audio tayyorlab bo'lmadi")
    return dst


async def split_video(src: Path, max_bytes: int, *, max_parts: int = 12) -> list[Path]:
    """Katta videoni Telegram limitiga sig'adigan qismlarga bo'ladi.

    Qayta kodlanmaydi (`-c copy`) — tez ishlaydi va sifat yo'qolmaydi.
    Qismlar kalit kadrlarga tekislanadi, shuning uchun hajmlar biroz farq qilishi mumkin.
    """
    size = src.stat().st_size
    if size <= max_bytes:
        return [src]

    meta = await probe(src)
    duration = float(meta.get("duration") or 0)
    if duration <= 0:
        raise FFmpegError("davomiylik aniqlanmadi")

    # 8% zaxira — kalit kadrga tekislanishi hajmni biroz oshirishi mumkin
    parts_needed = min(max_parts, max(2, int(size / (max_bytes * 0.92)) + 1))
    segment = max(10.0, duration / parts_needed)

    out_dir = src.parent / f"{src.stem}_parts"
    out_dir.mkdir(exist_ok=True)
    pattern = out_dir / "part_%03d.mp4"

    args = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src),
        "-c", "copy",
        "-map", "0",
        "-f", "segment",
        "-segment_time", f"{segment:.2f}",
        "-reset_timestamps", "1",
        "-movflags", "+faststart",
        str(pattern),
    ]
    code, log = await _run(args)
    parts = sorted(out_dir.glob("part_*.mp4"))
    if code != 0 or not parts:
        raise FFmpegError(log.strip()[-400:] or "videoni bo'lib bo'lmadi")
    return parts


async def remux_mp4(src: Path) -> Path:
    """Faylni mp4 idishiga o'tkazadi (qayta kodlamasdan, `-c copy`).

    Faqat kerak bo'lganda chaqiriladi — mp4 bo'lsa fayl o'zi qaytariladi.
    """
    if src.suffix.lower() == ".mp4":
        return src
    dst = src.with_suffix(".mp4")
    args = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src), "-c", "copy", "-movflags", "+faststart", str(dst),
    ]
    code, log = await _run(args)
    if code != 0 or not dst.exists():
        return src          # o'girib bo'lmadi — asl faylni qaytaramiz
    with contextlib.suppress(Exception):
        src.unlink()
    return dst


async def make_thumbnail(src: Path, *, at: float = 1.0) -> Path | None:
    """Video uchun muqova rasmi."""
    dst = src.parent / f"{src.stem}_thumb.jpg"
    args = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{at:.2f}", "-i", str(src),
        "-frames:v", "1", "-vf", "scale=320:-2", str(dst),
    ]
    code, _ = await _run(args)
    return dst if code == 0 and dst.exists() else None
