"""
MediaGo — bot profilini sozlash (nom, tavsif, qisqa tavsif) uch tilda.

Ishlatish:
    python tools/setup_profile.py

Eslatma: avatarni (profil rasmini) Bot API o'zgartira olmaydi —
uni BotFather → /setuserpic → assets/icon.png orqali qo'ying.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aiogram import Bot  # noqa: E402

from config import BOT_TOKEN  # noqa: E402

NAME = "MediaGo"

# Bog'lanish uchun username. O'zgartirsangiz — skriptni qayta ishga tushiring.
CONTACT = "@Raximov_Severus"
CONTACT_LINE = {
    None: f"📮 Aloqa: {CONTACT}",
    "ru": f"📮 Связь: {CONTACT}",
    "en": f"📮 Contact: {CONTACT}",
}

# `/setdescription` — bot bo'sh chatida, /start dan oldin ko'rinadi (maks. 512 belgi)
DESCRIPTION = {
    None: (  # standart (o'zbekcha)
        "✨ MediaGo — sizning media yordamchingiz\n\n"
        "📥 Instagram, YouTube, TikTok va Snapchat havolasidan video, audio yoki rasm\n"
        "🎧 Qo'shiqni nomi, ovoz, video yoki rasm orqali topib beradi\n"
        "⭕️ Istalgan videoni dumaloq videoga aylantiradi\n"
        "🎭 Chiroyli nickname'lar yasaydi\n\n"
        "🇺🇿 🇷🇺 🇬🇧 uch tilda ishlaydi.\n"
        "Boshlash uchun /start bosing.\n\n"
        f"📮 Aloqa: {CONTACT}"
    ),
    "ru": (
        "✨ MediaGo — ваш медиа-помощник\n\n"
        "📥 Видео, аудио и фото по ссылке из Instagram, YouTube, TikTok и Snapchat\n"
        "🎧 Найдёт трек по названию, голосу, видео или картинке\n"
        "⭕️ Превратит любое видео в кружок\n"
        "🎭 Создаст красивые никнеймы\n\n"
        "🇺🇿 🇷🇺 🇬🇧 Работает на трёх языках.\n"
        "Нажмите /start, чтобы начать.\n\n"
        f"📮 Связь: {CONTACT}"
    ),
    "en": (
        "✨ MediaGo — your media companion\n\n"
        "📥 Video, audio or photos from Instagram, YouTube, TikTok and Snapchat links\n"
        "🎧 Finds any song by title, voice, video or image\n"
        "⭕️ Turns any video into a Telegram circle video\n"
        "🎭 Generates stylish nicknames\n\n"
        "🇺🇿 🇷🇺 🇬🇧 Available in three languages.\n"
        "Press /start to begin.\n\n"
        f"📮 Contact: {CONTACT}"
    ),
}

# `/setabouttext` — bot profilida ko'rinadi (maks. 120 belgi)
SHORT = {
    None: f"✨ Video · audio · rasm · musiqa · doira video · nickname\n📮 {CONTACT}",
    "ru": f"✨ Видео · аудио · фото · музыка · кружки · ники\n📮 {CONTACT}",
    "en": f"✨ Video · audio · photos · music · circle videos · nicknames\n📮 {CONTACT}",
}

# Telegram chegaralari
MAX_DESCRIPTION = 512
MAX_SHORT = 120


async def main() -> int:
    if not BOT_TOKEN:
        print("❌ .env da BOT_TOKEN yo'q.")
        return 1

    # Chegaralarni oldindan tekshiramiz — API rad etib qolmasin
    problems = []
    for code, text in DESCRIPTION.items():
        if len(text) > MAX_DESCRIPTION:
            problems.append(f"tavsif [{code or 'default'}]: {len(text)}/{MAX_DESCRIPTION} belgi")
    for code, text in SHORT.items():
        if len(text) > MAX_SHORT:
            problems.append(f"qisqa tavsif [{code or 'default'}]: {len(text)}/{MAX_SHORT} belgi")
    if problems:
        print("❌ Matn chegaradan oshdi:")
        for p in problems:
            print(f"   • {p}")
        return 1

    bot = Bot(BOT_TOKEN)
    try:
        me = await bot.me()
        print(f"🤖 @{me.username} sozlanmoqda…")

        await bot.set_my_name(name=NAME)
        print(f"   ✔ nomi → {NAME}")

        for code, text in DESCRIPTION.items():
            await bot.set_my_description(description=text, language_code=code)
            print(f"   ✔ tavsif [{code or 'default'}] {len(text)} belgi")

        for code, text in SHORT.items():
            await bot.set_my_short_description(short_description=text, language_code=code)
            print(f"   ✔ qisqa tavsif [{code or 'default'}] {len(text)} belgi")

        print("\n✅ Tayyor. Avatarni BotFather → /setuserpic → assets/icon.png orqali qo'ying.")
    finally:
        await bot.session.close()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
