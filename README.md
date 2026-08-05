<div align="center">

<img src="assets/logo.png" width="160" alt="MediaGo">

# ✨ MediaGo

**Telegram media boti** — yuklash · musiqa · doira video · nickname

`aiogram 3` · `yt-dlp` · `ffmpeg` · `Shazam` · 🇺🇿 🇷🇺 🇬🇧

</div>

---

## 📦 Nima qila oladi

| Bo'lim | Tavsif |
|---|---|
| 📥 **Media yuklash** | Instagram, YouTube, TikTok, Snapchat (+ Facebook, X, Pinterest, Likee, VK) havolasidan **video**, **audio (mp3)**, **rasm/post** yoki to'g'ridan-to'g'ri **doira video**. Tugmalar yo'qolmaydi — bitta havoladan hammasini ketma-ket olish mumkin. |
| 🎧 **Musiqa topish** | 4 usul: ✍️ nomi/ijrochisi · 🎤 ovozli xabar (Shazam) · 🎬 video ichidagi fon musiqasi · 🖼 skrinshotdagi yozuv (OCR). Topilgan qo'shiq mp3 bo'lib keladi. |
| ⭕️ **Doira video** | Istalgan videoni Telegram video note'ga aylantiradi. 3 uslub: ✂️ kesish · 🌫 blur fon · ⬛️ qora fon. 512×512, 60 soniyagacha. |
| 🎭 **Nickname** | ✨ 20+ Unicode shrift · 💠 bezakli ramkalar · 🎮 gaming/klan uslubi · 🎲 tasodifiy taxalluslar. Bosilsa nusxalanadi. |
| 🌍 **Til** | O'zbekcha · Русский · English — istalgan vaqtda `/lang` orqali almashtiriladi. |

Qo'shimcha: xabar effektlari (🔥🎉❤️), jonli yuklanish animatsiyalari va foiz chizig'i, "aqlli" qabul (havola/video/ovoz yuborsangiz bot o'zi tushunadi).

---

## 🚀 O'rnatish

### 1. Talablar

- **Python 3.10+**
- **ffmpeg** (majburiy — konvertatsiya uchun)
  ```powershell
  winget install Gyan.FFmpeg          # Windows
  sudo apt install ffmpeg             # Debian / Ubuntu
  brew install ffmpeg                 # macOS
  ```
- **Tesseract OCR** *(ixtiyoriy — "rasm orqali musiqa topish" uchun)*
  ```powershell
  winget install UB-Mannheim.TesseractOCR
  ```

### 2. Loyihani tayyorlash

```bash
pip install -r requirements.txt
copy .env.example .env          # Linux/macOS: cp .env.example .env
```

`.env` faylini oching va [@BotFather](https://t.me/BotFather) dan olingan tokenni yozing:

```env
BOT_TOKEN=123456789:AAE...
```

### 3. Brend assetlarini yaratish

```bash
python tools/make_assets.py
```

Natija: `assets/logo.png`, `icon.png`, `logo_wide.png`, `intro.gif`, `intro.mp4`.

### 4. Ishga tushirish

```bash
python bot.py
```

Telegram'da botga `/start` yuboring 🎉

---

## ⚙️ Sozlamalar (`.env`)

| Kalit | Standart | Tavsif |
|---|---|---|
| `BOT_TOKEN` | — | **Majburiy.** BotFather tokeni |
| `ADMINS` | — | Admin ID lari, vergul bilan |
| `DEFAULT_LANG` | `uz` | `uz` · `ru` · `en` |
| `MAX_FILE_MB` | `48` | Bot API limiti 50 MB. Lokal Bot API server bilan 2000 gacha ko'tarish mumkin |
| `DOWNLOAD_DIR` | `downloads` | Vaqtinchalik fayllar papkasi (avtomatik tozalanadi) |
| `FFMPEG` / `FFPROBE` | `ffmpeg` / `ffprobe` | PATH da bo'lmasa to'liq yo'lni yozing |
| `COOKIES_FILE` | — | Instagram yopiq postlari uchun `cookies.txt` (Netscape format) |
| `CIRCLE_MAX_SEC` | `60` | Doira video davomiyligi (Telegram limiti 60) |
| `RATE_LIMIT_SEC` | `0.8` | Anti-flood oynasi |

---

## 🗂 Tuzilma

```
MediaGo_Bot/
├── bot.py                  # kirish nuqtasi: Bot, Dispatcher, polling
├── config.py               # .env dan barcha sozlamalar
│
├── core/
│   ├── i18n.py             # uz / ru / en tarjimalar + t()
│   ├── storage.py          # SQLite (foydalanuvchi, til, statistika) + callback tokenlari
│   ├── middleware.py       # til aniqlash · anti-flood
│   ├── animations.py       # Loader, progress bar, chat action, effektlar
│   ├── states.py           # FSM holatlari
│   ├── ui.py               # xabarni xavfsiz tahrirlash, file_id keshi
│   └── files.py            # Telegram fayllarini saqlash
│
├── keyboards/kb.py         # barcha inline va reply klaviaturalar
│
├── services/
│   ├── downloader.py       # yt-dlp: info, video, audio, rasm, qidiruv
│   ├── videotools.py       # ffmpeg: doira video, audio ajratish, probe, thumbnail
│   ├── music.py            # iTunes/Deezer qidiruv + Shazam + OCR
│   └── nickname.py         # Unicode shriftlar, bezaklar, gaming, tasodifiy
│
├── handlers/
│   ├── start.py            # /start, til tanlash, menyu, yordam, bot haqida
│   ├── download.py         # 1-bo'lim
│   ├── music.py            # 2-bo'lim
│   ├── circle.py           # 3-bo'lim
│   ├── nickname.py         # 4-bo'lim
│   └── smart.py            # "aqlli" qabul — eng oxirgi router
│
├── tools/make_assets.py    # logo + intro animatsiya generatori
└── assets/                 # yaratilgan brend fayllari
```

---

## 🎨 Brend

| Rang | HEX |
|---|---|
| Violet | `#7C3AED` |
| Magenta | `#EC4899` |
| Indigo | `#4F46E5` |
| Cyan | `#22D3EE` |

Logotip — gradientli yumaloq kvadrat, ichida orbitali «play» belgisi (media + harakat = **MediaGo**).
`assets/icon.png` ni BotFather'da `/setuserpic` orqali bot avatariga qo'ying.

---

## 🌍 Yangi til qo'shish

1. `core/i18n.py` → `LANGUAGES` ga qator qo'shing, masalan `"kk": "🇰🇿 Қазақша"`.
2. `TRANSLATIONS` ichida `"kk": { ... }` lug'atini yarating.
3. Tayyor — yetishmagan kalitlar avtomatik o'zbekchadan olinadi, tugmalar esa o'zi yangilanadi.

---

## 🛠 Muammolarni hal qilish

| Muammo | Yechim |
|---|---|
| `ffmpeg topilmadi` | ffmpeg ni o'rnating yoki `.env` da `FFMPEG=` ga to'liq yo'lni yozing |
| Instagram "login required" | Brauzerdan `cookies.txt` eksport qilib `COOKIES_FILE` ga ko'rsating |
| `📦 Fayl juda katta` | Telegram limiti 50 MB. Cheksiz yuklash uchun [lokal Bot API server](https://github.com/tdlib/telegram-bot-api) ni ishlatib `MAX_FILE_MB` ni oshiring |
| Ovoz orqali topilmayapti | `pip install shazamio`, keyin 5–15 soniyalik toza yozuv yuboring |
| Rasm orqali ishlamayapti | Tesseract OCR binary o'rnatilmagan |
| YouTube xato beradi | `pip install -U yt-dlp` (ekstraktorlar tez-tez yangilanadi) |

---

## 📄 Litsenziya

Shaxsiy va ta'limiy foydalanish uchun. Yuklab olingan kontentga mualliflik huquqi
egalarining shartlari qo'llaniladi — platformalarning foydalanish qoidalariga rioya qiling.
