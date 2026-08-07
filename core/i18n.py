"""MediaGo — ko'p tillilik (i18n).

Qo'llab-quvvatlanadigan tillar: uz / ru / en.
Yangi til qo'shish uchun LANGUAGES ga qator qo'shing va TRANSLATIONS ichida
shu kod bilan lug'at yarating — yetishmagan kalitlar avtomatik "uz" dan olinadi.
"""
from __future__ import annotations

from typing import Any

LANGUAGES: dict[str, str] = {
    "uz": "🇺🇿 O'zbekcha",
    "ru": "🇷🇺 Русский",
    "en": "🇬🇧 English",
}

FALLBACK = "uz"

TRANSLATIONS: dict[str, dict[str, str]] = {
    # ══════════════════════════════════════════════════════════
    #  O'ZBEKCHA
    # ══════════════════════════════════════════════════════════
    "uz": {
        # — Til —
        "choose_lang": "🌍 <b>Tilni tanlang</b>\n\nIltimos, muloqot tilini tanlang:",
        "lang_changed": "✅ Til o'zgartirildi: <b>{language}</b>",
        "menu_lang": "🌍 Til",

        # — Start / menyu —
        "start_caption": (
            "<b>✨ MediaGo</b> — sizning media yordamchingiz\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Salom, <b>{name}</b>! 👋\n\n"
            "Men quyidagilarni qila olaman:\n\n"
            "📥 <b>Yuklovchi</b> — Instagram, YouTube, TikTok va Snapchat\n"
            "    havolasidan <i>video</i>, <i>audio</i> yoki <i>rasm</i>\n"
            "🎧 <b>Musiqa qidiruv</b> — nomi, ijrochisi, ovoz, video yoki\n"
            "    rasm orqali qo'shiqni topaman\n"
            "⭕️ <b>Doira video</b> — istalgan videoni Telegram\n"
            "    dumaloq videosiga aylantiraman\n"
            "🎭 <b>Nickname</b> — chiroyli va noyob taxalluslar yasayman\n\n"
            "👇 Quyidagi bo'limlardan birini tanlang:"
        ),
        "main_menu": "🏠 <b>Asosiy menyu</b>\n━━━━━━━━━━━━━━━━━━━━\nKerakli bo'limni tanlang 👇",
        "menu_download": "📥 Media yuklash",
        "menu_music": "🎧 Musiqa topish",
        "menu_circle": "⭕️ Doira video",
        "menu_nick": "🎭 Nickname yasash",
        "menu_help": "❓ Yordam",
        "menu_playlists": "🎶 Playlistlar",
        "menu_about": "💎 Bot haqida",
        "btn_back": "◀️ Orqaga",
        "btn_home": "🏠 Bosh menyu",
        "btn_cancel": "✖️ Bekor qilish",
        "canceled": "✖️ Bekor qilindi.",

        # — Yuklovchi —
        "dl_intro": (
            "📥 <b>MEDIA YUKLASH</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Menga havolani yuboring — men uni tahlil qilaman va\n"
            "<b>Video / Audio / Rasm</b> tugmalarini chiqaraman.\n\n"
            "🟣 Instagram — reels, post, story, IGTV\n"
            "🔴 YouTube — video, shorts, music\n"
            "⚫️ TikTok — suvsiz (watermark yo'q)\n"
            "🟡 Snapchat — spotlight, story\n\n"
            "💡 <i>Tugmalar yo'qolmaydi — bir havoladan ham video,\n"
            "ham audio, ham rasmni ketma-ket olishingiz mumkin.</i>"
        ),
        "dl_send_link": "🔗 Havolani yuboring:",
        "dl_bad_link": (
            "⚠️ <b>Havola tanilmadi</b>\n\n"
            "To'g'ri havola yuboring, masalan:\n"
            "<code>https://www.instagram.com/reel/…</code>\n"
            "<code>https://youtu.be/…</code>\n"
            "<code>https://vt.tiktok.com/…</code>"
        ),
        "dl_found": (
            "{icon} <b>{platform}</b> topildi!\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{title}\n\n"
            "Nima yuklab beray? 👇"
        ),
        "dl_btn_video": "🎬 Video",
        "dl_btn_audio": "🎵 Audio",
        "dl_btn_photo": "🖼 Rasm / Post",
        "dl_btn_info": "ℹ️ Ma'lumot",
        "dl_btn_quality": "⚙️ Sifat",
        "dl_parts_mark": "qismlab",
        "dl_quality_title": (
            "⚙️ <b>Sifatni tanlang</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "📌 {title}\n\n"
            "Telegram bitta faylga <b>{limit} MB</b> chegara qo'yadi.\n"
            "Undan katta variantlar avtomatik <b>qismlarga bo'lib</b> yuboriladi ✂️\n\n"
            "👇 Kerakli sifatni tanlang:"
        ),
        "dl_auto_quality": "📉 Hajmi katta — <b>{height}p</b> sifat tanlandi.",
        "dl_splitting": "✂️ Katta video qismlarga bo'linmoqda…",
        "dl_part_caption": "📦 <b>{i}/{n}-qism</b> · {title}",
        "dl_parts_done": (
            "✅ <b>Tayyor!</b> Video <b>{n}</b> qismga bo'lib yuborildi.\n"
            "<i>Qismlarni ketma-ket ko'ring yoki birlashtirib oling.</i>"
        ),
        "dl_part_too_big": "⚠️ {i}-qism baribir katta ({size} MB) — o'tkazib yuborildi.",
        "dl_analyzing": "🔍 Havola tahlil qilinmoqda…",
        "dl_downloading": "⬇️ Yuklanmoqda…",
        "dl_converting": "🎛 Konvertatsiya qilinmoqda…",
        "dl_uploading": "📤 Telegram'ga yuborilmoqda…",
        "dl_done": "✅ <b>Tayyor!</b> Boshqa tugmani ham bosishingiz mumkin 👆",
        "dl_no_audio": "🔇 Bu havolada audio yo'q.",
        "dl_no_photo": "🖼 Bu havolada rasm topilmadi.",
        "dl_no_video": "🎬 Bu havolada video topilmadi.",
        "dl_too_big": "📦 Fayl juda katta ({size} MB). Telegram limiti — {limit} MB.",
        "in_too_big": (
            "📥 <b>Bu videoni qabul qila olmayman</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Fayl hajmi: <b>{size} MB</b>\n"
            "Telegram botlarga foydalanuvchidan <b>{limit} MB</b> gacha\n"
            "fayl olishga ruxsat beradi — bu Telegram cheklovi.\n\n"
            "💡 <b>Yechim:</b> videoning <b>havolasini</b> yuboring —\n"
            "havoladan istalgan hajmdagi videoni o'zim yuklab olaman."
        ),
        "dl_error": "❌ Yuklab bo'lmadi.\n<code>{err}</code>",
        "dl_expired": "⌛️ Bu so'rov eskirgan. Havolani qaytadan yuboring.",
        "dl_unsupported": (
            "🤷 <b>Bu havoladan yuklab bo'lmaydi</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Men <b>media</b> havolalari bilan ishlayman:\n"
            "🟣 Instagram · 🔴 YouTube · ⚫️ TikTok · 🟡 Snapchat\n\n"
            "💡 <i>Telegram kanali havolasini yubordingizmi?</i>\n"
            "Undan yuklab bo'lmaydi — kanaldagi <b>videoni</b> menga\n"
            "to'g'ridan-to'g'ri yuboring, men uni qayta ishlayman."
        ),
        "dl_caption": "{icon} <b>{title}</b>\n{meta}\n\n🤖 @{bot}",
        "dl_info": (
            "ℹ️ <b>Ma'lumot</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "📌 Nomi: <b>{title}</b>\n"
            "👤 Muallif: <b>{uploader}</b>\n"
            "⏱ Davomiyligi: <b>{duration}</b>\n"
            "👁 Ko'rishlar: <b>{views}</b>\n"
            "🌐 Manba: <b>{platform}</b>"
        ),

        # — Musiqa —
        "mu_intro": (
            "🎧 <b>MUSIQA QIDIRUV</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Qo'shiqni <b>4 xil</b> usulda topib beraman:\n\n"
            "✍️ <b>Nomi / ijrochisi</b> — matn yozing\n"
            "🎤 <b>Ovozli xabar</b> — kuyni kuylang yoki eshittiring\n"
            "🎬 <b>Video</b> — videodagi fon musiqasini aniqlayman\n"
            "🖼 <b>Rasm</b> — skrinshotdagi yozuvni o'qiyman\n\n"
            "🔥 <b>Top mashhur</b> — har bir davlatning eng zo'r xitlari\n"
            "📈 <b>Trend yangi</b> — shu haftaning dunyo trendlari\n\n"
            "🌍 <i>Top va Trendda 🇺🇿 o'zbek, 🇷🇺 rus, 🇧🇷 phonk va boshqa "
            "davlatlarning qo'shiqlari chiqadi.</i>\n\n"
            "👇 Usulni tanlang:"
        ),
        "mu_btn_text": "✍️ Nomi / ijrochisi",
        "mu_btn_voice": "🎤 Ovozli xabar",
        "mu_btn_video": "🎬 Video orqali",
        "mu_btn_photo": "🖼 Rasm orqali",
        "mu_ask_text": "✍️ Qo'shiq nomini yoki ijrochi ismini yozing:\n\n<i>Masalan: Yulduz Usmonova — Alla</i>",
        "mu_ask_voice": "🎤 Ovozli xabar yuboring (5–15 soniya kifoya).\n\n<i>Kuyni telefon dinamigiga yaqin tuting.</i>",
        "mu_ask_video": "🎬 Videoni yuboring — fon musiqasini aniqlayman.",
        "mu_ask_photo": "🖼 Rasmni yuboring — undagi qo'shiq nomini o'qib qidiraman.",
        "mu_listening": "👂 Tinglayapman…",
        "mu_recognizing": "🧠 Qo'shiq aniqlanmoqda…",
        "mu_searching": "🔎 Qidirilmoqda…",
        "mu_reading": "🔤 Rasmdagi matn o'qilmoqda…",
        "mu_results": "🎼 <b>Topildi ({n} ta)</b>\n━━━━━━━━━━━━━━━━━━━━\nYuklab olish uchun tanlang 👇",
        "mu_list_artist": (
            "🎤 <b>{artist}</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 <b>{n}</b> ta qo'shiq topildi{extra}\n"
            "📄 {page}/{pages}-sahifa\n\n"
            "Yuklab olish uchun tanlang 👇"
        ),
        "mu_list_extra": " · ➕ boshqa ijrochilardan {k} ta",
        "mu_list_plain": (
            "🎼 <b>«{query}»</b> bo'yicha natijalar\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 Jami <b>{n}</b> ta · 📄 {page}/{pages}-sahifa\n\n"
            "Yuklab olish uchun tanlang 👇"
        ),
        "mu_prev": "◀️ Oldingi",
        "mu_next": "Keyingi ▶️",
        "mu_btn_top": "🔥 Top mashhur",
        "mu_btn_trend": "📈 Trend yangi",
        "mu_chart_top": "Dunyo bo'ylab eng mashhurlar",
        "mu_chart_new": "Dunyo trendi — yangi qo'shiqlar",
        "mu_chart_top_sub": "Har bir davlatning eng ko'p tinglangan xitlari — phonk ham ichida",
        "mu_chart_new_sub": "Shu hafta chiqqan va eng ko'p ko'rilayotgan qo'shiqlar — 🇺🇿 🇷🇺 🇧🇷 phonk va boshqa davlatlar",
        "mu_list_chart": (
            "{icon} <b>{title}</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>{sub}</i>\n\n"
            "🎵 <b>{n}</b> ta qo'shiq · 📄 {page}/{pages}-sahifa\n\n"
            "Yuklab olish uchun tanlang 👇"
        ),
        "mu_chart_loading": "🔥 Dunyo bo'ylab mashhurlar yig'ilmoqda…",
        "mu_chart_loading_new": "🌍 Dunyo bo'ylab trendlar yig'ilmoqda…",

        # — Top / Trend: davlat tanlash —
        "mu_top_pick": (
            "🔥 <b>TOP MASHHUR — DAVLATLAR</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Qaysi davlatning <b>eng mashhur</b> qo'shiqlarini\n"
            "ko'rmoqchisiz?\n\n"
            "👇 Davlatni tanlang:"
        ),
        "mu_trend_pick": (
            "🌍 <b>TREND — DAVLATLAR</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Qaysi davlatning <b>hozirgi trend</b> qo'shiqlarini\n"
            "ko'rmoqchisiz?\n\n"
            "👇 Davlatni tanlang:"
        ),
        "mu_country_loading": "🎧 {country} trendi yuklanmoqda…",
        "mu_country_loading_top": "🔥 {country} top xitlari yuklanmoqda…",
        "mu_list_country": (
            "{flag} <b>{country} — hozirgi trend</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>Shu davlatda ayni paytda eng ko'p tinglanayotgan qo'shiqlar</i>\n\n"
            "🎵 <b>{n}</b> ta qo'shiq · 📄 {page}/{pages}-sahifa\n\n"
            "Yuklab olish uchun tanlang 👇"
        ),
        "mu_list_country_top": (
            "{flag} <b>{country} — eng mashhurlar</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>Shu davlatning eng ko'p tinglangan xitlari (phonk ham)</i>\n\n"
            "🎵 <b>{n}</b> ta qo'shiq · 📄 {page}/{pages}-sahifa\n\n"
            "Yuklab olish uchun tanlang 👇"
        ),
        "mu_btn_countries": "🌐 Boshqa davlat",
        "cn_world": "Dunyo bo'ylab",
        "cn_uz": "O'zbekiston",
        "cn_ru": "Rossiya",
        "cn_en": "AQSH",
        "cn_gb": "Angliya",
        "cn_tr": "Turkiya",
        "cn_kz": "Qozog'iston",
        "cn_kr": "Koreya",
        "cn_es": "Ispaniya",
        "cn_in": "Hindiston",
        "cn_ar": "Arab davlatlari",
        "cn_az": "Ozarbayjon",
        "cn_de": "Germaniya",
        "cn_br": "Braziliya",
        "cn_jp": "Yaponiya",
        "cn_fr": "Fransiya",
        "cn_it": "Italiya",
        "cn_mx": "Meksika",
        "cn_pl": "Polsha",
        "cn_ua": "Ukraina",
        "cn_id": "Indoneziya",
        "cn_ca": "Kanada",
        "cn_au": "Avstraliya",
        "mu_recognized": (
            "🎯 <b>Aniqlandi!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 <b>{title}</b>\n"
            "👤 {artist}\n\n"
            "Yuklab olish uchun tugmani bosing 👇"
        ),
        "mu_not_found": "😕 Hech narsa topilmadi. Boshqacha urinib ko'ring.",
        "mu_downloading": "⬇️ Qo'shiq yuklanmoqda…",
        "mu_ocr_missing": (
            "⚠️ Rasmdan matn o'qish moduli o'rnatilmagan.\n"
            "Iltimos, qo'shiq nomini matn ko'rinishida yozing."
        ),
        "mu_ocr_empty": "😕 Rasmda o'qiladigan matn topilmadi. Nomini yozib yuboring.",
        "mu_shazam_missing": (
            "⚠️ Ovoz orqali aniqlash moduli o'rnatilmagan.\n"
            "<code>pip install shazamio</code> buyrug'ini bajaring."
        ),
        "mu_btn_download": "⬇️ Yuklab olish",
        "mu_btn_again": "🔁 Yana qidirish",

        # — Playlist —
        "mu_btn_playlist": "🎶 Playlist",
        "pl_intro": (
            "🎶 <b>MENING PLAYLISTIM</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 <b>{n}</b> ta qo'shiq · 📄 {page}/{pages}-sahifa\n\n"
            "▶️ Tinglash uchun qo'shiqni bosing\n"
            "🗑 O'chirish uchun yonidagi savatchani bosing"
        ),
        "pl_empty": (
            "🎶 <b>MENING PLAYLISTIM</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Playlist hozircha bo'sh.\n\n"
            "💡 <i>Musiqa qidiruvdan yuklab olgan har bir qo'shiq\n"
            "shu yerga avtomatik qo'shilib boradi.</i>"
        ),
        "pl_saved": "🎶 Playlistga qo'shildi",
        "pl_removed": "🗑 Playlistdan o'chirildi",
        "pl_gone": "😕 Bu qo'shiq playlistda topilmadi.",
        "pl_btn_clear": "🧹 Tozalash",
        "pl_ask_clear": (
            "🧹 <b>Playlistni tozalash</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Barcha <b>{n}</b> ta qo'shiq o'chiriladi.\n\n"
            "⚠️ Bu amalni qaytarib bo'lmaydi. Davom etamizmi?"
        ),
        "pl_btn_clear_yes": "🗑 Ha, o'chirilsin",
        "pl_cleared": "🧹 Playlist tozalandi.",
        "pl_exists": "ℹ️ Bu qo'shiq allaqachon playlistda",
        "menu_group": "➕ Guruhga qo'shish",

        # — Playlistlar bo'limi (bosh menyudan) —
        "pls_intro": (
            "🎶 <b>PLAYLISTLAR</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Saqlangan qo'shiqlaringiz va medialaringiz shu yerda.\n\n"
            "🎵 <b>Musiqa playlist</b> — yuklab olingan qo'shiqlar\n"
            "🎬 <b>Video playlist</b> — saqlangan media havolalar\n\n"
            "👇 Bo'limni tanlang:"
        ),
        "pls_btn_music": "🎵 Musiqa playlist",
        "pls_btn_video": "🎬 Video playlist",

        # — Media playlist («Media yuklash» bo'limi) —
        "mpl_intro": (
            "🎬 <b>MEDIA PLAYLIST</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎞 <b>{n}</b> ta media · 📄 {page}/{pages}-sahifa\n\n"
            "▶️ Qayta yuklash uchun ustiga bosing\n"
            "🗑 O'chirish uchun yonidagi savatchani bosing"
        ),
        "mpl_empty": (
            "🎬 <b>MEDIA PLAYLIST</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Media playlist hozircha bo'sh.\n\n"
            "💡 <i>Havoladan biror narsa yuklaganingizdan so'ng\n"
            "«Playlistga o'tkazilsinmi?» tugmasini bossangiz —\n"
            "u shu yerga tushadi.</i>"
        ),
        "mpl_saved": "🎬 Media playlistga qo'shildi",
        "mpl_exists": "ℹ️ Bu havola allaqachon media playlistda",
        "mpl_removed": "🗑 Media playlistdan o'chirildi",
        "mpl_gone": "😕 Bu media playlistda topilmadi.",
        "mpl_opening": "🔄 Havola qayta tayyorlanmoqda…",
        "mpl_btn_clear": "🧹 Tozalash",
        "mpl_ask_clear": (
            "🧹 <b>Media playlistni tozalash</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Barcha <b>{n}</b> ta yozuv o'chiriladi.\n\n"
            "⚠️ Bu amalni qaytarib bo'lmaydi. Davom etamizmi?"
        ),
        "mpl_btn_clear_yes": "🗑 Ha, o'chirilsin",
        "mpl_cleared": "🧹 Media playlist tozalandi.",
        "dl_btn_mpl": "🎬 Media playlist",
        "dl_btn_save_media": "💾 Playlistga o'tkazilsinmi?",
        "dl_btn_save_audio": "🎶 Musiqa playlistiga o'tkazilsinmi?",
        "mu_btn_save": "🎶 Musiqa playlistiga yuklash",
        "mpl_btn_save": "🎬 Video playlistiga yuklash",
        "pl_btn_select": "☑️ Belgilash",
        "pl_btn_select_off": "✖️ Belgilashni bekor qilish",
        "pl_btn_select_all": "✔️ Hammasini belgilash",
        "pl_btn_delete_sel": "🗑 O'chirish ({n})",
        "pl_select_hint": (
            "☑️ <b>Belgilab o'chirish</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Kerakli yozuvlarni bosib belgilang, so'ng\n"
            "«🗑 O'chirish» tugmasini bosing.\n\n"
            "✅ Belgilangan: <b>{k}</b> ta · jami <b>{n}</b> ta"
        ),
        "pl_none_selected": "Avval kamida bitta yozuvni belgilang",
        "pl_removed_many": "🗑 {k} ta yozuv o'chirildi",
        "dl_from_cache": "⚡️ Tayyor — darhol yuborildi",

        # — Doira video —
        "ci_intro": (
            "⭕️ <b>DOIRA VIDEO</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Istalgan videoni Telegram'ning <b>dumaloq videosiga</b>\n"
            "aylantirib beraman.\n\n"
            "📤 Menga video yuboring (yoki video havolasini).\n\n"
            "⚙️ Avtomatik: 512×512 kvadrat, maks. 60 soniya\n"
            "💡 <i>Uzun video bo'lsa — boshidan 60 soniya olinadi.</i>"
        ),
        "ci_ask": "📤 Videoni yuboring:",
        "ci_style": (
            "🎨 <b>Uslubni tanlang</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Videoni doira ichiga qanday joylashtiray?"
        ),
        "ci_btn_crop": "✂️ Kesish (to'ldiradi)",
        "ci_btn_blur": "🌫 Blur fon (to'liq ko'rinadi)",
        "ci_btn_pad": "⬛️ Qora fon",
        "ci_processing": "⚙️ Doira videoga aylantirilmoqda…",
        "ci_done": "⭕️ <b>Tayyor!</b> Boshqa uslubni ham sinab ko'ring 👆",
        "ci_not_video": "⚠️ Bu video emas. Iltimos, video yuboring.",
        "ci_error": "❌ Konvertatsiya qilib bo'lmadi.\n<code>{err}</code>",

        # — Nickname —
        "ni_intro": (
            "🎭 <b>NICKNAME YASASH</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Sizga chiroyli va noyob taxallus yasab beraman.\n\n"
            "✨ <b>Stilli yozuv</b> — ismingizni 20+ shriftda\n"
            "💠 <b>Bezakli</b> — ramzlar bilan bezatilgan\n"
            "🎮 <b>Gaming</b> — PUBG / CS / Free Fire uslubi\n"
            "🎲 <b>Tasodifiy</b> — noldan yangi nick\n\n"
            "👇 Turini tanlang:"
        ),
        "ni_btn_style": "✨ Stilli yozuv",
        "ni_btn_decor": "💠 Bezakli",
        "ni_btn_gaming": "🎮 Gaming",
        "ni_btn_random": "🎲 Tasodifiy",
        "ni_ask_name": "✍️ Ism yoki so'zni yozing (lotin harflarida):\n\n<i>Masalan: Aziz</i>",
        "ni_generating": "🎨 Yaratilmoqda…",
        "ni_result": (
            "{icon} <b>{kind}</b> — «{name}»\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{items}\n\n"
            "💡 <i>Nusxalash uchun ustiga bosing.</i>"
        ),
        "ni_random_result": (
            "🎲 <b>Tasodifiy nickname'lar</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{items}\n\n"
            "💡 <i>Nusxalash uchun ustiga bosing.</i>"
        ),
        "ni_btn_more": "🔁 Yana yasash",
        "ni_btn_change": "✍️ Boshqa so'z",
        "ni_ascii_only": "⚠️ Faqat lotin harflari va raqamlardan foydalaning (2–20 belgi).",

        # — Umumiy —
        "help": (
            "❓ <b>YORDAM</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<b>Buyruqlar:</b>\n"
            "/start — botni qayta ishga tushirish\n"
            "/menu — asosiy menyu\n"
            "/lang — tilni o'zgartirish\n"
            "/help — shu yordam\n\n"
            "<b>Tez usul:</b> istalgan havolani to'g'ridan-to'g'ri\n"
            "yuboring — bot uni o'zi taniydi.\n"
            "Video yuborsangiz — doira video tugmasi chiqadi.\n"
            "Ovozli xabar yuborsangiz — qo'shiq aniqlanadi.\n\n"
            "📮 Savol yoki taklif: /start → 💎 Bot haqida"
        ),
        "about": (
            "💎 <b>MediaGo haqida</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "MediaGo — barcha mashhur platformalardan media yuklab\n"
            "beruvchi, musiqa taniydigan va kontent yasaydigan\n"
            "ko'p funksiyali bot.\n\n"
            "⚡️ Versiya: <b>1.0</b>\n"
            "🌍 Tillar: O'zbekcha · Русский · English\n"
            "🛠 Texnologiya: aiogram 3 · yt-dlp · ffmpeg · Shazam\n"
            "👨‍💻 Bot yaratuvchisi: {creator}\n\n"
            "📊 <b>Statistika</b>\n"
            "👥 Foydalanuvchilar: <b>{users}</b>\n"
            "📥 Yuklamalar: <b>{downloads}</b>"
        ),
        "rate_limited": "⏳ Sekinroq… bir soniya kuting.",
        "unknown": (
            "🤔 Tushunmadim.\n\n"
            "Havola yuboring yoki quyidagi menyudan bo'lim tanlang 👇"
        ),
        "smart_link": "🔗 Havola aniqlandi! Nima qilay? 👇",
        "smart_video": "🎬 Video qabul qilindi! Nima qilay? 👇",
        "smart_btn_circle": "⭕️ Doira video qilish",
        "smart_btn_music": "🎧 Musiqasini topish",
        "smart_btn_audio": "🎵 Audio ajratish",

        # — Majburiy obuna —
        "sub_required": (
            "🔒 <b>Botdan foydalanish uchun obuna bo'ling</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "MediaGo'dan bemalol foydalanish uchun quyidagi\n"
            "kanal(lar)ga a'zo bo'ling 👇\n\n"
            "So'ng <b>«Tekshirish»</b> tugmasini bosing."
        ),
        "sub_btn_check": "✅ Tekshirish",
        "sub_not_yet": "❌ Siz hali barcha kanallarga obuna bo'lmadingiz.",
        "sub_ok": "🎉 Rahmat! Endi botdan to'liq foydalanishingiz mumkin.",

        # — Bloklangan foydalanuvchi —
        "banned": (
            "🚫 <b>Siz bloklangansiz</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Botdan foydalanish imkoniyatingiz cheklangan.\n"
            "{reason}"
        ),
        "banned_reason": "\n<b>Sabab:</b> {text}",

        # — Referal —
        "menu_ref": "🔗 Do'st taklif qilish",
        "ref_intro": (
            "🔗 <b>DO'ST TAKLIF QILISH</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Do'stlaringizni taklif qiling va reytingda ko'tariling!\n\n"
            "👥 Siz taklif qilgansiz: <b>{count}</b> ta\n"
            "🏆 Reytingdagi o'rningiz: <b>{rank}</b>\n"
            "{next}\n"
            "🔗 <b>Sizning havolangiz:</b>\n"
            "<code>{link}</code>\n\n"
            "💡 <i>Havolani nusxalab do'stlaringizga yuboring —\n"
            "ular botga kirganda siz hisobga olinasiz.</i>"
        ),
        "ref_next": "🎁 Keyingi mukofot: <b>{title}</b> — yana <b>{left}</b> ta taklif\n",
        "ref_btn_share": "📤 Do'stlarga ulashish",
        "ref_btn_board": "🏆 Reyting",
        "ref_share_text": "MediaGo — Instagram, YouTube, TikTok'dan video va musiqa yuklovchi bot 🎬🎧",
        "ref_board": (
            "🏆 <b>REYTING — TOP 10</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{rows}\n\n"
            "👤 Sizning natijangiz: <b>{count}</b> ta taklif"
        ),
        "ref_board_empty": "<i>Hozircha hech kim do'st taklif qilmagan. Birinchi bo'ling!</i>",
        "ref_joined": "🎉 <b>{name}</b> sizning havolangiz orqali qo'shildi!\n👥 Jami takliflaringiz: <b>{count}</b>",
        "ref_reward": "🎁 <b>Tabriklaymiz!</b> Siz «{title}» mukofotini qo'lga kiritdingiz!",
        "ref_disabled": "ℹ️ Referal tizimi hozircha o'chirilgan.",
    },

    # ══════════════════════════════════════════════════════════
    #  РУССКИЙ
    # ══════════════════════════════════════════════════════════
    "ru": {
        "choose_lang": "🌍 <b>Выберите язык</b>\n\nПожалуйста, выберите язык общения:",
        "lang_changed": "✅ Язык изменён: <b>{language}</b>",
        "menu_lang": "🌍 Язык",

        "start_caption": (
            "<b>✨ MediaGo</b> — ваш медиа-помощник\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Привет, <b>{name}</b>! 👋\n\n"
            "Вот что я умею:\n\n"
            "📥 <b>Загрузчик</b> — Instagram, YouTube, TikTok и Snapchat:\n"
            "    <i>видео</i>, <i>аудио</i> или <i>фото</i> по ссылке\n"
            "🎧 <b>Поиск музыки</b> — по названию, исполнителю, голосу,\n"
            "    видео или картинке\n"
            "⭕️ <b>Кружок</b> — превращу любое видео в круглое\n"
            "    видео Telegram\n"
            "🎭 <b>Никнеймы</b> — красивые и уникальные ники\n\n"
            "👇 Выберите раздел:"
        ),
        "main_menu": "🏠 <b>Главное меню</b>\n━━━━━━━━━━━━━━━━━━━━\nВыберите раздел 👇",
        "menu_download": "📥 Скачать медиа",
        "menu_music": "🎧 Найти музыку",
        "menu_circle": "⭕️ Кружок",
        "menu_nick": "🎭 Генератор ников",
        "menu_help": "❓ Помощь",
        "menu_playlists": "🎶 Плейлисты",
        "menu_about": "💎 О боте",
        "btn_back": "◀️ Назад",
        "btn_home": "🏠 Главное меню",
        "btn_cancel": "✖️ Отмена",
        "canceled": "✖️ Отменено.",

        "dl_intro": (
            "📥 <b>ЗАГРУЗКА МЕДИА</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Отправьте ссылку — я проанализирую её и покажу кнопки\n"
            "<b>Видео / Аудио / Фото</b>.\n\n"
            "🟣 Instagram — reels, посты, истории, IGTV\n"
            "🔴 YouTube — видео, shorts, music\n"
            "⚫️ TikTok — без водяного знака\n"
            "🟡 Snapchat — spotlight, истории\n\n"
            "💡 <i>Кнопки не исчезают — из одной ссылки можно получить\n"
            "и видео, и аудио, и фото по очереди.</i>"
        ),
        "dl_send_link": "🔗 Отправьте ссылку:",
        "dl_bad_link": (
            "⚠️ <b>Ссылка не распознана</b>\n\n"
            "Отправьте корректную ссылку, например:\n"
            "<code>https://www.instagram.com/reel/…</code>\n"
            "<code>https://youtu.be/…</code>\n"
            "<code>https://vt.tiktok.com/…</code>"
        ),
        "dl_found": (
            "{icon} <b>{platform}</b> найдено!\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{title}\n\n"
            "Что скачать? 👇"
        ),
        "dl_btn_video": "🎬 Видео",
        "dl_btn_audio": "🎵 Аудио",
        "dl_btn_photo": "🖼 Фото / Пост",
        "dl_btn_info": "ℹ️ Информация",
        "dl_btn_quality": "⚙️ Качество",
        "dl_parts_mark": "частями",
        "dl_quality_title": (
            "⚙️ <b>Выберите качество</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "📌 {title}\n\n"
            "Telegram ограничивает один файл <b>{limit} МБ</b>.\n"
            "Всё, что больше, будет отправлено <b>частями</b> ✂️\n\n"
            "👇 Выберите качество:"
        ),
        "dl_auto_quality": "📉 Файл большой — выбрано качество <b>{height}p</b>.",
        "dl_splitting": "✂️ Делю большое видео на части…",
        "dl_part_caption": "📦 <b>Часть {i}/{n}</b> · {title}",
        "dl_parts_done": (
            "✅ <b>Готово!</b> Видео отправлено <b>{n}</b> частями.\n"
            "<i>Смотрите по порядку или склейте их.</i>"
        ),
        "dl_part_too_big": "⚠️ Часть {i} всё ещё велика ({size} МБ) — пропущена.",
        "dl_analyzing": "🔍 Анализирую ссылку…",
        "dl_downloading": "⬇️ Скачиваю…",
        "dl_converting": "🎛 Конвертирую…",
        "dl_uploading": "📤 Отправляю в Telegram…",
        "dl_done": "✅ <b>Готово!</b> Можете нажать и другие кнопки 👆",
        "dl_no_audio": "🔇 Здесь нет аудио.",
        "dl_no_photo": "🖼 Фото не найдено.",
        "dl_no_video": "🎬 Видео не найдено.",
        "dl_too_big": "📦 Файл слишком большой ({size} МБ). Лимит Telegram — {limit} МБ.",
        "in_too_big": (
            "📥 <b>Не могу принять это видео</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Размер файла: <b>{size} МБ</b>\n"
            "Telegram разрешает ботам получать от пользователя\n"
            "файлы до <b>{limit} МБ</b> — это ограничение Telegram.\n\n"
            "💡 <b>Решение:</b> отправьте <b>ссылку</b> на видео —\n"
            "по ссылке я скачаю видео любого размера."
        ),
        "dl_error": "❌ Не удалось скачать.\n<code>{err}</code>",
        "dl_expired": "⌛️ Запрос устарел. Отправьте ссылку заново.",
        "dl_unsupported": (
            "🤷 <b>С этой ссылки скачать нельзя</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Я работаю со ссылками на <b>медиа</b>:\n"
            "🟣 Instagram · 🔴 YouTube · ⚫️ TikTok · 🟡 Snapchat\n\n"
            "💡 <i>Это ссылка на Telegram-канал?</i>\n"
            "Из неё скачать нельзя — перешлите мне <b>само видео</b>\n"
            "из канала, и я его обработаю."
        ),
        "dl_caption": "{icon} <b>{title}</b>\n{meta}\n\n🤖 @{bot}",
        "dl_info": (
            "ℹ️ <b>Информация</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "📌 Название: <b>{title}</b>\n"
            "👤 Автор: <b>{uploader}</b>\n"
            "⏱ Длительность: <b>{duration}</b>\n"
            "👁 Просмотры: <b>{views}</b>\n"
            "🌐 Источник: <b>{platform}</b>"
        ),

        "mu_intro": (
            "🎧 <b>ПОИСК МУЗЫКИ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Найду трек <b>4 способами</b>:\n\n"
            "✍️ <b>Название / исполнитель</b> — напишите текстом\n"
            "🎤 <b>Голосовое</b> — напойте или дайте послушать\n"
            "🎬 <b>Видео</b> — распознаю фоновую музыку\n"
            "🖼 <b>Картинка</b> — прочитаю текст со скриншота\n\n"
            "🔥 <b>Топ популярных</b> — хиты каждой страны\n"
            "📈 <b>В тренде</b> — мировые тренды этой недели\n\n"
            "🌍 <i>В Топе и Тренде — 🇺🇿 узбекские, 🇷🇺 русские, 🇧🇷 phonk "
            "и песни других стран.</i>\n\n"
            "👇 Выберите способ:"
        ),
        "mu_btn_text": "✍️ Название / исполнитель",
        "mu_btn_voice": "🎤 Голосовое",
        "mu_btn_video": "🎬 По видео",
        "mu_btn_photo": "🖼 По картинке",
        "mu_ask_text": "✍️ Напишите название трека или имя исполнителя:\n\n<i>Например: Imagine Dragons — Believer</i>",
        "mu_ask_voice": "🎤 Отправьте голосовое (5–15 секунд).\n\n<i>Держите телефон ближе к источнику звука.</i>",
        "mu_ask_video": "🎬 Отправьте видео — распознаю фоновую музыку.",
        "mu_ask_photo": "🖼 Отправьте картинку — прочитаю название трека.",
        "mu_listening": "👂 Слушаю…",
        "mu_recognizing": "🧠 Распознаю трек…",
        "mu_searching": "🔎 Ищу…",
        "mu_reading": "🔤 Читаю текст с картинки…",
        "mu_results": "🎼 <b>Найдено ({n})</b>\n━━━━━━━━━━━━━━━━━━━━\nВыберите для скачивания 👇",
        "mu_list_artist": (
            "🎤 <b>{artist}</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 Найдено <b>{n}</b> треков{extra}\n"
            "📄 Страница {page}/{pages}\n\n"
            "Выберите для скачивания 👇"
        ),
        "mu_list_extra": " · ➕ {k} от других исполнителей",
        "mu_list_plain": (
            "🎼 Результаты по <b>«{query}»</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 Всего <b>{n}</b> · 📄 Страница {page}/{pages}\n\n"
            "Выберите для скачивания 👇"
        ),
        "mu_prev": "◀️ Назад",
        "mu_next": "Вперёд ▶️",
        "mu_btn_top": "🔥 Топ популярных",
        "mu_btn_trend": "📈 В тренде",
        "mu_chart_top": "Мировой топ — самые популярные",
        "mu_chart_new": "Мировой тренд — новые песни",
        "mu_chart_top_sub": "Хиты каждой страны с наибольшим числом прослушиваний — включая phonk",
        "mu_chart_new_sub": "Вышли на этой неделе и набирают больше всего просмотров — 🇺🇿 🇷🇺 🇧🇷 phonk и другие страны",
        "mu_list_chart": (
            "{icon} <b>{title}</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>{sub}</i>\n\n"
            "🎵 <b>{n}</b> треков · 📄 Страница {page}/{pages}\n\n"
            "Выберите для скачивания 👇"
        ),
        "mu_chart_loading": "🔥 Собираю хиты со всего мира…",
        "mu_chart_loading_new": "🌍 Собираю тренды со всего мира…",

        # — Топ / Тренд: выбор страны —
        "mu_top_pick": (
            "🔥 <b>ТОП — СТРАНЫ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Хиты какой страны показать?\n\n"
            "👇 Выберите страну:"
        ),
        "mu_trend_pick": (
            "🌍 <b>ТРЕНД — СТРАНЫ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Тренды какой страны показать <b>прямо сейчас</b>?\n\n"
            "👇 Выберите страну:"
        ),
        "mu_country_loading": "🎧 Загружаю тренды: {country}…",
        "mu_country_loading_top": "🔥 Загружаю топ: {country}…",
        "mu_list_country": (
            "{flag} <b>{country} — сейчас в тренде</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>Что слушают в этой стране прямо сейчас</i>\n\n"
            "🎵 <b>{n}</b> треков · 📄 Страница {page}/{pages}\n\n"
            "Выберите для скачивания 👇"
        ),
        "mu_list_country_top": (
            "{flag} <b>{country} — самые популярные</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>Главные хиты этой страны (включая phonk)</i>\n\n"
            "🎵 <b>{n}</b> треков · 📄 Страница {page}/{pages}\n\n"
            "Выберите для скачивания 👇"
        ),
        "mu_btn_countries": "🌐 Другая страна",
        "cn_world": "Весь мир",
        "cn_uz": "Узбекистан",
        "cn_ru": "Россия",
        "cn_en": "США",
        "cn_gb": "Англия",
        "cn_tr": "Турция",
        "cn_kz": "Казахстан",
        "cn_kr": "Корея",
        "cn_es": "Испания",
        "cn_in": "Индия",
        "cn_ar": "Арабские страны",
        "cn_az": "Азербайджан",
        "cn_de": "Германия",
        "cn_br": "Бразилия",
        "cn_jp": "Япония",
        "cn_fr": "Франция",
        "cn_it": "Италия",
        "cn_mx": "Мексика",
        "cn_pl": "Польша",
        "cn_ua": "Украина",
        "cn_id": "Индонезия",
        "cn_ca": "Канада",
        "cn_au": "Австралия",
        "mu_recognized": (
            "🎯 <b>Распознано!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 <b>{title}</b>\n"
            "👤 {artist}\n\n"
            "Нажмите кнопку, чтобы скачать 👇"
        ),
        "mu_not_found": "😕 Ничего не найдено. Попробуйте иначе.",
        "mu_downloading": "⬇️ Скачиваю трек…",
        "mu_ocr_missing": (
            "⚠️ Модуль распознавания текста не установлен.\n"
            "Пожалуйста, напишите название трека текстом."
        ),
        "mu_ocr_empty": "😕 Текст на картинке не найден. Напишите название.",
        "mu_shazam_missing": (
            "⚠️ Модуль распознавания по звуку не установлен.\n"
            "Выполните: <code>pip install shazamio</code>"
        ),
        "mu_btn_download": "⬇️ Скачать",
        "mu_btn_again": "🔁 Искать ещё",

        "mu_btn_playlist": "🎶 Плейлист",
        "pl_intro": (
            "🎶 <b>МОЙ ПЛЕЙЛИСТ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 <b>{n}</b> треков · 📄 страница {page}/{pages}\n\n"
            "▶️ Нажмите на трек, чтобы прослушать\n"
            "🗑 Корзина рядом — удалить трек"
        ),
        "pl_empty": (
            "🎶 <b>МОЙ ПЛЕЙЛИСТ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Плейлист пока пуст.\n\n"
            "💡 <i>Каждый трек, скачанный через поиск музыки,\n"
            "попадает сюда автоматически.</i>"
        ),
        "pl_saved": "🎶 Добавлено в плейлист",
        "pl_removed": "🗑 Удалено из плейлиста",
        "pl_gone": "😕 Этот трек не найден в плейлисте.",
        "pl_btn_clear": "🧹 Очистить",
        "pl_ask_clear": (
            "🧹 <b>Очистить плейлист</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Будут удалены все <b>{n}</b> треков.\n\n"
            "⚠️ Действие необратимо. Продолжить?"
        ),
        "pl_btn_clear_yes": "🗑 Да, удалить",
        "pl_cleared": "🧹 Плейлист очищен.",
        "pl_exists": "ℹ️ Этот трек уже в плейлисте",
        "menu_group": "➕ Добавить в группу",

        # — Раздел «Плейлисты» (из главного меню) —
        "pls_intro": (
            "🎶 <b>ПЛЕЙЛИСТЫ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Здесь всё, что вы сохранили.\n\n"
            "🎵 <b>Музыкальный плейлист</b> — скачанные треки\n"
            "🎬 <b>Видео плейлист</b> — сохранённые медиа-ссылки\n\n"
            "👇 Выберите раздел:"
        ),
        "pls_btn_music": "🎵 Музыкальный плейлист",
        "pls_btn_video": "🎬 Видео плейлист",

        # — Медиа плейлист (раздел «Скачать медиа») —
        "mpl_intro": (
            "🎬 <b>МЕДИА ПЛЕЙЛИСТ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎞 <b>{n}</b> медиа · 📄 Страница {page}/{pages}\n\n"
            "▶️ Нажмите, чтобы скачать снова\n"
            "🗑 Корзина рядом — удалить"
        ),
        "mpl_empty": (
            "🎬 <b>МЕДИА ПЛЕЙЛИСТ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Медиа плейлист пока пуст.\n\n"
            "💡 <i>После загрузки по ссылке нажмите кнопку\n"
            "«Перенести в плейлист?» — и медиа появится здесь.</i>"
        ),
        "mpl_saved": "🎬 Добавлено в медиа плейлист",
        "mpl_exists": "ℹ️ Эта ссылка уже в медиа плейлисте",
        "mpl_removed": "🗑 Удалено из медиа плейлиста",
        "mpl_gone": "😕 Это медиа не найдено в плейлисте.",
        "mpl_opening": "🔄 Готовлю ссылку заново…",
        "mpl_btn_clear": "🧹 Очистить",
        "mpl_ask_clear": (
            "🧹 <b>Очистить медиа плейлист</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Будут удалены все <b>{n}</b> записей.\n\n"
            "⚠️ Действие необратимо. Продолжаем?"
        ),
        "mpl_btn_clear_yes": "🗑 Да, удалить",
        "mpl_cleared": "🧹 Медиа плейлист очищен.",
        "dl_btn_mpl": "🎬 Медиа плейлист",
        "dl_btn_save_media": "💾 Перенести в плейлист?",
        "dl_btn_save_audio": "🎶 Перенести в музыкальный плейлист?",
        "mu_btn_save": "🎶 В музыкальный плейлист",
        "mpl_btn_save": "🎬 В видео плейлист",
        "pl_btn_select": "☑️ Выбрать",
        "pl_btn_select_off": "✖️ Отменить выбор",
        "pl_btn_select_all": "✔️ Выбрать все",
        "pl_btn_delete_sel": "🗑 Удалить ({n})",
        "pl_select_hint": (
            "☑️ <b>Выбор и удаление</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Отметьте нужные записи нажатием, затем\n"
            "нажмите «🗑 Удалить».\n\n"
            "✅ Отмечено: <b>{k}</b> · всего <b>{n}</b>"
        ),
        "pl_none_selected": "Сначала отметьте хотя бы одну запись",
        "pl_removed_many": "🗑 Удалено записей: {k}",
        "dl_from_cache": "⚡️ Готово — отправлено мгновенно",

        "ci_intro": (
            "⭕️ <b>КРУГЛОЕ ВИДЕО</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Превращу любое видео в <b>кружок</b> Telegram.\n\n"
            "📤 Отправьте видео (или ссылку на видео).\n\n"
            "⚙️ Автоматически: 512×512, максимум 60 секунд\n"
            "💡 <i>Если видео длиннее — возьму первые 60 секунд.</i>"
        ),
        "ci_ask": "📤 Отправьте видео:",
        "ci_style": (
            "🎨 <b>Выберите стиль</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Как вписать видео в круг?"
        ),
        "ci_btn_crop": "✂️ Обрезать (заполнить)",
        "ci_btn_blur": "🌫 Размытый фон",
        "ci_btn_pad": "⬛️ Чёрный фон",
        "ci_processing": "⚙️ Делаю кружок…",
        "ci_done": "⭕️ <b>Готово!</b> Попробуйте и другой стиль 👆",
        "ci_not_video": "⚠️ Это не видео. Отправьте, пожалуйста, видео.",
        "ci_error": "❌ Не удалось конвертировать.\n<code>{err}</code>",

        "ni_intro": (
            "🎭 <b>ГЕНЕРАТОР НИКОВ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Создам красивый и уникальный ник.\n\n"
            "✨ <b>Стильный шрифт</b> — ваше имя в 20+ шрифтах\n"
            "💠 <b>С украшениями</b> — символы и рамки\n"
            "🎮 <b>Gaming</b> — в стиле PUBG / CS / Free Fire\n"
            "🎲 <b>Случайный</b> — новый ник с нуля\n\n"
            "👇 Выберите тип:"
        ),
        "ni_btn_style": "✨ Стильный шрифт",
        "ni_btn_decor": "💠 С украшениями",
        "ni_btn_gaming": "🎮 Gaming",
        "ni_btn_random": "🎲 Случайный",
        "ni_ask_name": "✍️ Напишите имя или слово (латиницей):\n\n<i>Например: Aziz</i>",
        "ni_generating": "🎨 Генерирую…",
        "ni_result": (
            "{icon} <b>{kind}</b> — «{name}»\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{items}\n\n"
            "💡 <i>Нажмите, чтобы скопировать.</i>"
        ),
        "ni_random_result": (
            "🎲 <b>Случайные никнеймы</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{items}\n\n"
            "💡 <i>Нажмите, чтобы скопировать.</i>"
        ),
        "ni_btn_more": "🔁 Ещё",
        "ni_btn_change": "✍️ Другое слово",
        "ni_ascii_only": "⚠️ Используйте только латиницу и цифры (2–20 символов).",

        "help": (
            "❓ <b>ПОМОЩЬ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<b>Команды:</b>\n"
            "/start — перезапустить бота\n"
            "/menu — главное меню\n"
            "/lang — сменить язык\n"
            "/help — эта справка\n\n"
            "<b>Быстрый способ:</b> просто отправьте ссылку —\n"
            "бот распознает её сам.\n"
            "Отправите видео — предложу сделать кружок.\n"
            "Отправите голосовое — распознаю музыку.\n\n"
            "📮 Вопросы: /start → 💎 О боте"
        ),
        "about": (
            "💎 <b>О MediaGo</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "MediaGo — многофункциональный бот: скачивает медиа\n"
            "с популярных платформ, распознаёт музыку и создаёт\n"
            "контент.\n\n"
            "⚡️ Версия: <b>1.0</b>\n"
            "🌍 Языки: O'zbekcha · Русский · English\n"
            "🛠 Технологии: aiogram 3 · yt-dlp · ffmpeg · Shazam\n"
            "👨‍💻 Создатель бота: {creator}\n\n"
            "📊 <b>Статистика</b>\n"
            "👥 Пользователей: <b>{users}</b>\n"
            "📥 Загрузок: <b>{downloads}</b>"
        ),
        "rate_limited": "⏳ Помедленнее… подождите секунду.",
        "unknown": (
            "🤔 Не понял.\n\n"
            "Отправьте ссылку или выберите раздел в меню 👇"
        ),
        "smart_link": "🔗 Ссылка распознана! Что сделать? 👇",
        "smart_video": "🎬 Видео получено! Что сделать? 👇",
        "smart_btn_circle": "⭕️ Сделать кружок",
        "smart_btn_music": "🎧 Найти музыку",
        "smart_btn_audio": "🎵 Извлечь аудио",

        "sub_required": (
            "🔒 <b>Подпишитесь, чтобы пользоваться ботом</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Для полного доступа к MediaGo подпишитесь\n"
            "на канал(ы) ниже 👇\n\n"
            "Затем нажмите <b>«Проверить»</b>."
        ),
        "sub_btn_check": "✅ Проверить",
        "sub_not_yet": "❌ Вы ещё не подписаны на все каналы.",
        "sub_ok": "🎉 Спасибо! Теперь бот доступен полностью.",

        "banned": (
            "🚫 <b>Вы заблокированы</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Доступ к боту ограничен.\n"
            "{reason}"
        ),
        "banned_reason": "\n<b>Причина:</b> {text}",

        "menu_ref": "🔗 Пригласить друзей",
        "ref_intro": (
            "🔗 <b>ПРИГЛАСИТЬ ДРУЗЕЙ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Приглашайте друзей и поднимайтесь в рейтинге!\n\n"
            "👥 Вы пригласили: <b>{count}</b>\n"
            "🏆 Место в рейтинге: <b>{rank}</b>\n"
            "{next}\n"
            "🔗 <b>Ваша ссылка:</b>\n"
            "<code>{link}</code>\n\n"
            "💡 <i>Скопируйте ссылку и отправьте друзьям —\n"
            "их переходы засчитаются вам.</i>"
        ),
        "ref_next": "🎁 Следующая награда: <b>{title}</b> — ещё <b>{left}</b> приглашений\n",
        "ref_btn_share": "📤 Поделиться",
        "ref_btn_board": "🏆 Рейтинг",
        "ref_share_text": "MediaGo — бот для скачивания видео и музыки из Instagram, YouTube, TikTok 🎬🎧",
        "ref_board": (
            "🏆 <b>РЕЙТИНГ — ТОП 10</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{rows}\n\n"
            "👤 Ваш результат: <b>{count}</b> приглашений"
        ),
        "ref_board_empty": "<i>Пока никто не приглашал друзей. Будьте первым!</i>",
        "ref_joined": "🎉 <b>{name}</b> присоединился по вашей ссылке!\n👥 Всего приглашений: <b>{count}</b>",
        "ref_reward": "🎁 <b>Поздравляем!</b> Вы получили награду «{title}»!",
        "ref_disabled": "ℹ️ Реферальная система сейчас отключена.",
    },

    # ══════════════════════════════════════════════════════════
    #  ENGLISH
    # ══════════════════════════════════════════════════════════
    "en": {
        "choose_lang": "🌍 <b>Choose your language</b>\n\nPlease pick the language you prefer:",
        "lang_changed": "✅ Language changed: <b>{language}</b>",
        "menu_lang": "🌍 Language",

        "start_caption": (
            "<b>✨ MediaGo</b> — your media companion\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Hi, <b>{name}</b>! 👋\n\n"
            "Here is what I can do:\n\n"
            "📥 <b>Downloader</b> — Instagram, YouTube, TikTok, Snapchat:\n"
            "    grab <i>video</i>, <i>audio</i> or <i>photos</i> from a link\n"
            "🎧 <b>Music finder</b> — by title, artist, voice, video or image\n"
            "⭕️ <b>Video note</b> — turn any video into a Telegram circle\n"
            "🎭 <b>Nickname maker</b> — stylish and unique nicknames\n\n"
            "👇 Pick a section below:"
        ),
        "main_menu": "🏠 <b>Main menu</b>\n━━━━━━━━━━━━━━━━━━━━\nChoose a section 👇",
        "menu_download": "📥 Download media",
        "menu_music": "🎧 Find music",
        "menu_circle": "⭕️ Video note",
        "menu_nick": "🎭 Nickname maker",
        "menu_help": "❓ Help",
        "menu_playlists": "🎶 Playlists",
        "menu_about": "💎 About",
        "btn_back": "◀️ Back",
        "btn_home": "🏠 Main menu",
        "btn_cancel": "✖️ Cancel",
        "canceled": "✖️ Cancelled.",

        "dl_intro": (
            "📥 <b>MEDIA DOWNLOADER</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Send me a link — I'll analyse it and show\n"
            "<b>Video / Audio / Photo</b> buttons.\n\n"
            "🟣 Instagram — reels, posts, stories, IGTV\n"
            "🔴 YouTube — videos, shorts, music\n"
            "⚫️ TikTok — no watermark\n"
            "🟡 Snapchat — spotlight, stories\n\n"
            "💡 <i>Buttons stay put — grab video, audio and photos\n"
            "from the same link one after another.</i>"
        ),
        "dl_send_link": "🔗 Send the link:",
        "dl_bad_link": (
            "⚠️ <b>Link not recognised</b>\n\n"
            "Send a valid link, for example:\n"
            "<code>https://www.instagram.com/reel/…</code>\n"
            "<code>https://youtu.be/…</code>\n"
            "<code>https://vt.tiktok.com/…</code>"
        ),
        "dl_found": (
            "{icon} <b>{platform}</b> detected!\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{title}\n\n"
            "What should I fetch? 👇"
        ),
        "dl_btn_video": "🎬 Video",
        "dl_btn_audio": "🎵 Audio",
        "dl_btn_photo": "🖼 Photo / Post",
        "dl_btn_info": "ℹ️ Info",
        "dl_btn_quality": "⚙️ Quality",
        "dl_parts_mark": "in parts",
        "dl_quality_title": (
            "⚙️ <b>Choose quality</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "📌 {title}\n\n"
            "Telegram caps a single file at <b>{limit} MB</b>.\n"
            "Anything larger is sent <b>split into parts</b> ✂️\n\n"
            "👇 Pick a quality:"
        ),
        "dl_auto_quality": "📉 File is large — picked <b>{height}p</b>.",
        "dl_splitting": "✂️ Splitting the large video…",
        "dl_part_caption": "📦 <b>Part {i}/{n}</b> · {title}",
        "dl_parts_done": (
            "✅ <b>Done!</b> The video was sent in <b>{n}</b> parts.\n"
            "<i>Watch them in order or merge them.</i>"
        ),
        "dl_part_too_big": "⚠️ Part {i} is still too large ({size} MB) — skipped.",
        "dl_analyzing": "🔍 Analysing the link…",
        "dl_downloading": "⬇️ Downloading…",
        "dl_converting": "🎛 Converting…",
        "dl_uploading": "📤 Uploading to Telegram…",
        "dl_done": "✅ <b>Done!</b> Feel free to tap the other buttons 👆",
        "dl_no_audio": "🔇 No audio here.",
        "dl_no_photo": "🖼 No photo found.",
        "dl_no_video": "🎬 No video found.",
        "dl_too_big": "📦 File too large ({size} MB). Telegram limit is {limit} MB.",
        "in_too_big": (
            "📥 <b>I can't accept this video</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "File size: <b>{size} MB</b>\n"
            "Telegram lets bots receive files up to <b>{limit} MB</b>\n"
            "from users — that's a Telegram restriction.\n\n"
            "💡 <b>Workaround:</b> send the video <b>link</b> instead —\n"
            "from a link I can download any size."
        ),
        "dl_error": "❌ Download failed.\n<code>{err}</code>",
        "dl_expired": "⌛️ This request expired. Send the link again.",
        "dl_unsupported": (
            "🤷 <b>Nothing to download from this link</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "I work with <b>media</b> links:\n"
            "🟣 Instagram · 🔴 YouTube · ⚫️ TikTok · 🟡 Snapchat\n\n"
            "💡 <i>Is this a Telegram channel link?</i>\n"
            "Those can't be downloaded — forward me the <b>video itself</b>\n"
            "from the channel and I'll handle it."
        ),
        "dl_caption": "{icon} <b>{title}</b>\n{meta}\n\n🤖 @{bot}",
        "dl_info": (
            "ℹ️ <b>Info</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "📌 Title: <b>{title}</b>\n"
            "👤 Author: <b>{uploader}</b>\n"
            "⏱ Duration: <b>{duration}</b>\n"
            "👁 Views: <b>{views}</b>\n"
            "🌐 Source: <b>{platform}</b>"
        ),

        "mu_intro": (
            "🎧 <b>MUSIC FINDER</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "I can find a track in <b>4 ways</b>:\n\n"
            "✍️ <b>Title / artist</b> — type it\n"
            "🎤 <b>Voice message</b> — hum it or play it\n"
            "🎬 <b>Video</b> — I'll detect the background music\n"
            "🖼 <b>Image</b> — I'll read text from a screenshot\n\n"
            "🔥 <b>Top popular</b> — each country's greatest hits\n"
            "📈 <b>Trending new</b> — this week's worldwide trends\n\n"
            "🌍 <i>Top and Trend include 🇺🇿 Uzbek, 🇷🇺 Russian, 🇧🇷 phonk "
            "and songs from other countries.</i>\n\n"
            "👇 Pick a method:"
        ),
        "mu_btn_text": "✍️ Title / artist",
        "mu_btn_voice": "🎤 Voice message",
        "mu_btn_video": "🎬 From video",
        "mu_btn_photo": "🖼 From image",
        "mu_ask_text": "✍️ Type the song title or artist name:\n\n<i>e.g. Imagine Dragons — Believer</i>",
        "mu_ask_voice": "🎤 Send a voice message (5–15 seconds).\n\n<i>Hold the phone close to the sound.</i>",
        "mu_ask_video": "🎬 Send the video — I'll detect the background music.",
        "mu_ask_photo": "🖼 Send the image — I'll read the track name from it.",
        "mu_listening": "👂 Listening…",
        "mu_recognizing": "🧠 Recognising the track…",
        "mu_searching": "🔎 Searching…",
        "mu_reading": "🔤 Reading text from the image…",
        "mu_results": "🎼 <b>Found ({n})</b>\n━━━━━━━━━━━━━━━━━━━━\nPick one to download 👇",
        "mu_list_artist": (
            "🎤 <b>{artist}</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 <b>{n}</b> tracks found{extra}\n"
            "📄 Page {page}/{pages}\n\n"
            "Pick one to download 👇"
        ),
        "mu_list_extra": " · ➕ {k} from other artists",
        "mu_list_plain": (
            "🎼 Results for <b>«{query}»</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 <b>{n}</b> total · 📄 Page {page}/{pages}\n\n"
            "Pick one to download 👇"
        ),
        "mu_prev": "◀️ Previous",
        "mu_next": "Next ▶️",
        "mu_btn_top": "🔥 Top popular",
        "mu_btn_trend": "📈 Trending new",
        "mu_chart_top": "Worldwide top — most popular",
        "mu_chart_new": "Worldwide trending — new songs",
        "mu_chart_top_sub": "Each country's most-played hits — including phonk",
        "mu_chart_new_sub": "Released this week and racking up views — 🇺🇿 🇷🇺 🇧🇷 phonk and other countries",
        "mu_list_chart": (
            "{icon} <b>{title}</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>{sub}</i>\n\n"
            "🎵 <b>{n}</b> tracks · 📄 Page {page}/{pages}\n\n"
            "Pick one to download 👇"
        ),
        "mu_chart_loading": "🔥 Collecting hits from around the world…",
        "mu_chart_loading_new": "🌍 Collecting trends from around the world…",

        # — Top / Trending: country picker —
        "mu_top_pick": (
            "🔥 <b>TOP — COUNTRIES</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Whose <b>most popular</b> songs do you want to see?\n\n"
            "👇 Pick a country:"
        ),
        "mu_trend_pick": (
            "🌍 <b>TRENDING — COUNTRIES</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Whose <b>current trending</b> songs do you want to see?\n\n"
            "👇 Pick a country:"
        ),
        "mu_country_loading": "🎧 Loading {country} trends…",
        "mu_country_loading_top": "🔥 Loading {country} top hits…",
        "mu_list_country": (
            "{flag} <b>{country} — trending now</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>What this country is playing right now</i>\n\n"
            "🎵 <b>{n}</b> tracks · 📄 Page {page}/{pages}\n\n"
            "Pick one to download 👇"
        ),
        "mu_list_country_top": (
            "{flag} <b>{country} — most popular</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>This country's biggest hits (including phonk)</i>\n\n"
            "🎵 <b>{n}</b> tracks · 📄 Page {page}/{pages}\n\n"
            "Pick one to download 👇"
        ),
        "mu_btn_countries": "🌐 Another country",
        "cn_world": "Worldwide",
        "cn_uz": "Uzbekistan",
        "cn_ru": "Russia",
        "cn_en": "USA",
        "cn_gb": "United Kingdom",
        "cn_tr": "Türkiye",
        "cn_kz": "Kazakhstan",
        "cn_kr": "Korea",
        "cn_es": "Spain",
        "cn_in": "India",
        "cn_ar": "Arab countries",
        "cn_az": "Azerbaijan",
        "cn_de": "Germany",
        "cn_br": "Brazil",
        "cn_jp": "Japan",
        "cn_fr": "France",
        "cn_it": "Italy",
        "cn_mx": "Mexico",
        "cn_pl": "Poland",
        "cn_ua": "Ukraine",
        "cn_id": "Indonesia",
        "cn_ca": "Canada",
        "cn_au": "Australia",
        "mu_recognized": (
            "🎯 <b>Recognised!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 <b>{title}</b>\n"
            "👤 {artist}\n\n"
            "Tap the button to download 👇"
        ),
        "mu_not_found": "😕 Nothing found. Try another way.",
        "mu_downloading": "⬇️ Downloading the track…",
        "mu_ocr_missing": (
            "⚠️ The OCR module isn't installed.\n"
            "Please type the track name instead."
        ),
        "mu_ocr_empty": "😕 No readable text in the image. Type the name instead.",
        "mu_shazam_missing": (
            "⚠️ Audio recognition module isn't installed.\n"
            "Run: <code>pip install shazamio</code>"
        ),
        "mu_btn_download": "⬇️ Download",
        "mu_btn_again": "🔁 Search again",

        "mu_btn_playlist": "🎶 Playlist",
        "pl_intro": (
            "🎶 <b>MY PLAYLIST</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎵 <b>{n}</b> tracks · 📄 page {page}/{pages}\n\n"
            "▶️ Tap a track to listen\n"
            "🗑 Tap the bin next to it to remove"
        ),
        "pl_empty": (
            "🎶 <b>MY PLAYLIST</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Your playlist is empty for now.\n\n"
            "💡 <i>Every track you download from music search\n"
            "is added here automatically.</i>"
        ),
        "pl_saved": "🎶 Added to playlist",
        "pl_removed": "🗑 Removed from playlist",
        "pl_gone": "😕 That track is no longer in your playlist.",
        "pl_btn_clear": "🧹 Clear",
        "pl_ask_clear": (
            "🧹 <b>Clear playlist</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "All <b>{n}</b> tracks will be deleted.\n\n"
            "⚠️ This cannot be undone. Continue?"
        ),
        "pl_btn_clear_yes": "🗑 Yes, delete",
        "pl_cleared": "🧹 Playlist cleared.",
        "pl_exists": "ℹ️ This track is already in your playlist",
        "menu_group": "➕ Add to group",

        # — Playlists hub (from the main menu) —
        "pls_intro": (
            "🎶 <b>PLAYLISTS</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Everything you saved lives here.\n\n"
            "🎵 <b>Music playlist</b> — downloaded tracks\n"
            "🎬 <b>Video playlist</b> — saved media links\n\n"
            "👇 Pick a section:"
        ),
        "pls_btn_music": "🎵 Music playlist",
        "pls_btn_video": "🎬 Video playlist",

        # — Media playlist (Download section) —
        "mpl_intro": (
            "🎬 <b>MEDIA PLAYLIST</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎞 <b>{n}</b> items · 📄 Page {page}/{pages}\n\n"
            "▶️ Tap an item to download it again\n"
            "🗑 Use the bin to remove it"
        ),
        "mpl_empty": (
            "🎬 <b>MEDIA PLAYLIST</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Your media playlist is empty.\n\n"
            "💡 <i>After downloading from a link, tap\n"
            "«Move to playlist?» and it will appear here.</i>"
        ),
        "mpl_saved": "🎬 Added to media playlist",
        "mpl_exists": "ℹ️ This link is already in your media playlist",
        "mpl_removed": "🗑 Removed from media playlist",
        "mpl_gone": "😕 This item is no longer in the playlist.",
        "mpl_opening": "🔄 Preparing the link again…",
        "mpl_btn_clear": "🧹 Clear",
        "mpl_ask_clear": (
            "🧹 <b>Clear media playlist</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "All <b>{n}</b> entries will be deleted.\n\n"
            "⚠️ This cannot be undone. Continue?"
        ),
        "mpl_btn_clear_yes": "🗑 Yes, delete",
        "mpl_cleared": "🧹 Media playlist cleared.",
        "dl_btn_mpl": "🎬 Media playlist",
        "dl_btn_save_media": "💾 Move to playlist?",
        "dl_btn_save_audio": "🎶 Move to music playlist?",
        "mu_btn_save": "🎶 Save to music playlist",
        "mpl_btn_save": "🎬 Save to video playlist",
        "pl_btn_select": "☑️ Select",
        "pl_btn_select_off": "✖️ Cancel selection",
        "pl_btn_select_all": "✔️ Select all",
        "pl_btn_delete_sel": "🗑 Delete ({n})",
        "pl_select_hint": (
            "☑️ <b>Select and delete</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Tap the entries you want, then press\n"
            "«🗑 Delete».\n\n"
            "✅ Selected: <b>{k}</b> · total <b>{n}</b>"
        ),
        "pl_none_selected": "Select at least one entry first",
        "pl_removed_many": "🗑 Deleted {k} entries",
        "dl_from_cache": "⚡️ Ready — sent instantly",

        "ci_intro": (
            "⭕️ <b>VIDEO NOTE</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "I'll turn any video into a Telegram <b>circle video</b>.\n\n"
            "📤 Send me a video (or a video link).\n\n"
            "⚙️ Automatic: 512×512 square, max 60 seconds\n"
            "💡 <i>Longer videos get trimmed to the first 60 seconds.</i>"
        ),
        "ci_ask": "📤 Send the video:",
        "ci_style": (
            "🎨 <b>Pick a style</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "How should the video fit the circle?"
        ),
        "ci_btn_crop": "✂️ Crop (fill)",
        "ci_btn_blur": "🌫 Blurred background",
        "ci_btn_pad": "⬛️ Black background",
        "ci_processing": "⚙️ Making the circle video…",
        "ci_done": "⭕️ <b>Done!</b> Try another style too 👆",
        "ci_not_video": "⚠️ That's not a video. Please send a video.",
        "ci_error": "❌ Conversion failed.\n<code>{err}</code>",

        "ni_intro": (
            "🎭 <b>NICKNAME MAKER</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "I'll craft a stylish, unique nickname for you.\n\n"
            "✨ <b>Fancy fonts</b> — your name in 20+ styles\n"
            "💠 <b>Decorated</b> — with symbols and frames\n"
            "🎮 <b>Gaming</b> — PUBG / CS / Free Fire style\n"
            "🎲 <b>Random</b> — a brand new nickname\n\n"
            "👇 Pick a type:"
        ),
        "ni_btn_style": "✨ Fancy fonts",
        "ni_btn_decor": "💠 Decorated",
        "ni_btn_gaming": "🎮 Gaming",
        "ni_btn_random": "🎲 Random",
        "ni_ask_name": "✍️ Type a name or word (latin letters):\n\n<i>e.g. Aziz</i>",
        "ni_generating": "🎨 Generating…",
        "ni_result": (
            "{icon} <b>{kind}</b> — «{name}»\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{items}\n\n"
            "💡 <i>Tap to copy.</i>"
        ),
        "ni_random_result": (
            "🎲 <b>Random nicknames</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{items}\n\n"
            "💡 <i>Tap to copy.</i>"
        ),
        "ni_btn_more": "🔁 More",
        "ni_btn_change": "✍️ Another word",
        "ni_ascii_only": "⚠️ Use latin letters and digits only (2–20 characters).",

        "help": (
            "❓ <b>HELP</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<b>Commands:</b>\n"
            "/start — restart the bot\n"
            "/menu — main menu\n"
            "/lang — change language\n"
            "/help — this help\n\n"
            "<b>Shortcut:</b> just send any link — the bot detects it.\n"
            "Send a video — I'll offer a circle video.\n"
            "Send a voice message — I'll recognise the music.\n\n"
            "📮 Questions: /start → 💎 About"
        ),
        "about": (
            "💎 <b>About MediaGo</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "MediaGo is an all-in-one bot: it downloads media from\n"
            "popular platforms, recognises music and creates content.\n\n"
            "⚡️ Version: <b>1.0</b>\n"
            "🌍 Languages: O'zbekcha · Русский · English\n"
            "🛠 Stack: aiogram 3 · yt-dlp · ffmpeg · Shazam\n"
            "👨‍💻 Bot creator: {creator}\n\n"
            "📊 <b>Stats</b>\n"
            "👥 Users: <b>{users}</b>\n"
            "📥 Downloads: <b>{downloads}</b>"
        ),
        "rate_limited": "⏳ Slow down… wait a second.",
        "unknown": (
            "🤔 I didn't get that.\n\n"
            "Send a link or pick a section from the menu 👇"
        ),
        "smart_link": "🔗 Link detected! What should I do? 👇",
        "smart_video": "🎬 Video received! What should I do? 👇",
        "smart_btn_circle": "⭕️ Make a circle video",
        "smart_btn_music": "🎧 Find the music",
        "smart_btn_audio": "🎵 Extract audio",

        "sub_required": (
            "🔒 <b>Subscribe to use the bot</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "To get full access to MediaGo, join the\n"
            "channel(s) below 👇\n\n"
            "Then tap <b>«Check»</b>."
        ),
        "sub_btn_check": "✅ Check",
        "sub_not_yet": "❌ You haven't joined all the channels yet.",
        "sub_ok": "🎉 Thanks! The bot is fully available now.",

        "banned": (
            "🚫 <b>You are banned</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Your access to this bot is restricted.\n"
            "{reason}"
        ),
        "banned_reason": "\n<b>Reason:</b> {text}",

        "menu_ref": "🔗 Invite friends",
        "ref_intro": (
            "🔗 <b>INVITE FRIENDS</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Invite friends and climb the leaderboard!\n\n"
            "👥 You invited: <b>{count}</b>\n"
            "🏆 Your rank: <b>{rank}</b>\n"
            "{next}\n"
            "🔗 <b>Your link:</b>\n"
            "<code>{link}</code>\n\n"
            "💡 <i>Copy the link and send it to friends —\n"
            "everyone who joins counts for you.</i>"
        ),
        "ref_next": "🎁 Next reward: <b>{title}</b> — <b>{left}</b> more invites\n",
        "ref_btn_share": "📤 Share",
        "ref_btn_board": "🏆 Leaderboard",
        "ref_share_text": "MediaGo — download videos and music from Instagram, YouTube, TikTok 🎬🎧",
        "ref_board": (
            "🏆 <b>LEADERBOARD — TOP 10</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "{rows}\n\n"
            "👤 Your score: <b>{count}</b> invites"
        ),
        "ref_board_empty": "<i>Nobody has invited anyone yet. Be the first!</i>",
        "ref_joined": "🎉 <b>{name}</b> joined via your link!\n👥 Total invites: <b>{count}</b>",
        "ref_reward": "🎁 <b>Congratulations!</b> You unlocked «{title}»!",
        "ref_disabled": "ℹ️ The referral system is currently disabled.",
    },
}


def t(key: str, lang: str | None = None, /, **kwargs: Any) -> str:
    """Kalit bo'yicha tarjimani qaytaradi va {…} o'rinlarini to'ldiradi.

    `key` va `lang` — faqat pozitsion (`/`). Shu sababli matn ichidagi
    `{key}` yoki `{lang}` o'rin egalari funksiya argumentlari bilan
    hech qachon to'qnashmaydi.
    """
    lang = (lang or FALLBACK).lower()
    table = TRANSLATIONS.get(lang) or TRANSLATIONS[FALLBACK]
    text = table.get(key) or TRANSLATIONS[FALLBACK].get(key) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return text
    return text
