# 🎯 MediaGo — loyihaning to'liq (mukammal) prompti

> Bu hujjat — botning **texnik topshirig'i**. Uni istalgan AI yordamchisiga
> (yoki dasturchiga) berib, loyihani noldan qayta qurish yoki kengaytirish mumkin.
> Har bir talab aniq, o'lchanadigan va tekshirib bo'ladigan qilib yozilgan.

---

## 1. Umumiy tavsif

**MediaGo** — Telegram uchun ko'p funksiyali media bot. To'rtta mustaqil bo'limdan
iborat: media yuklovchi, musiqa qidiruv, doira video yasovchi va nickname generatori.
Bot uch tilda (o'zbek, rus, ingliz) ishlaydi, zamonaviy vizual identifikatsiyaga,
jonli animatsiyalarga va Telegram xabar effektlariga ega.

**Texnologiyalar:**
`Python 3.10+` · `aiogram 3` (asinxron, FSM, middleware) · `yt-dlp` · `ffmpeg` ·
`shazamio` · `iTunes/Deezer API` · `pytesseract` (ixtiyoriy) · `Pillow` · `SQLite`

**Asosiy tamoyillar:**
1. **Hech narsa yo'qolmasin** — bosilgan tugma o'chib ketmaydi, faqat ✅ bilan belgilanadi va qayta bosilsa yana ishlaydi.
2. **Har doim javob bo'lsin** — har bir uzoq amal jonli animatsiya bilan kuzatiladi, har bir xato tushunarli matn bilan qaytariladi.
3. **Aqlli qabul** — foydalanuvchi menyuga kirmasdan havola/video/ovoz yuborsa ham bot tushunadi.
4. **Yumshoq degradatsiya** — ixtiyoriy modul (Shazam, OCR) o'rnatilmagan bo'lsa, bot qulamaydi, balki muqobil yo'l taklif qiladi.

---

## 2. Kirish ekrani (`/start`)

1. Foydalanuvchi **birinchi marta** kirsa — avval **til tanlash** ekrani chiqadi:
   🇺🇿 O'zbekcha · 🇷🇺 Русский · 🇬🇧 English (inline tugmalar, joriy til ✅ bilan).
2. Til tanlangach (yoki oldin tanlangan bo'lsa):
   - 1.3 soniyalik **✨ animatsiya** ("MediaGo ishga tushmoqda…", kadrlar almashadi);
   - **animatsiyali GIF/MP4** (`assets/intro.mp4`) + bot haqida to'liq tavsif caption'da;
   - Telegram **🎉 xabar effekti** (faqat shaxsiy chatlarda);
   - pastda **doimiy reply klaviatura** (4 bo'lim + til + yordam);
   - alohida xabarda **inline asosiy menyu**.
3. Caption tarkibi: salomlashish (ism bilan), 4 bo'lim tavsifi ikonkalar bilan, harakatga chaqiruv.

**Buyruqlar** (BotFather'da har til uchun alohida ro'yxatda):
`/start` · `/menu` · `/lang` · `/help`

---

## 3. Bo'lim 1 — 📥 Media yuklash

### Qo'llab-quvvatlanadigan platformalar
🟣 Instagram (reels, post, story, IGTV) · 🔴 YouTube (video, shorts, music) ·
⚫️ TikTok (suvsiz) · 🟡 Snapchat (spotlight, story)
*(bonus: Facebook, X/Twitter, Pinterest, Likee, VK, va yt-dlp qo'llab-quvvatlaydigan boshqalar)*

### Oqim
1. Foydalanuvchi havolani yuboradi (bo'limda yoki to'g'ridan-to'g'ri).
2. Bot havolani taniydi → platforma nomi va ikonkasi aniqlanadi.
3. **🔍 Tahlil animatsiyasi** ishlaydi, yt-dlp metama'lumot oladi.
4. Natija xabari: platforma + kontent nomi + **tugmalar to'plami**:

   | Tugma | Vazifa |
   |---|---|
   | 🎬 Video | eng yaxshi mp4 (≤1080p), thumbnail va o'lchamlari bilan |
   | 🎵 Audio | mp3 192 kbps, metadata va muqova rasmi bilan |
   | 🖼 Rasm / Post | postdagi barcha rasmlar (karusel — media guruh bo'lib) |
   | ℹ️ Ma'lumot | nomi, muallif, davomiyligi, ko'rishlar soni, manba |
   | ⭕️ Doira video | shu havoladagi videoni darrov video note qilib beradi |
   | 🏠 Bosh menyu | menyuga qaytish |

### Majburiy talablar
- **Tugmalar hech qachon o'chmaydi.** Bosilgani `✅` oladi, lekin faol qoladi — foydalanuvchi bitta havoladan ketma-ket video, audio va rasm ola oladi.
- Yuklash paytida **foiz chizig'i** (`▰▰▰▱▱▱ 42%`) va aylanuvchi kadrlar ko'rinadi; yt-dlp progress hook'i real vaqtda uzatiladi.
- Yuborishdan oldin **chat action** (`upload_video` / `upload_voice` / `upload_photo`) yuboriladi.
- Fayl `MAX_FILE_MB` dan katta bo'lsa — aniq o'lcham ko'rsatilgan tushunarli ogohlantirish.
- Yuborilgach vaqtinchalik fayllar **darhol o'chiriladi**; qolgan qoldiqlar har 30 daqiqada tozalanadi.
- Callback ma'lumoti 64 baytdan oshmasligi uchun **qisqa token** tizimi ishlatiladi (havola serverda saqlanadi).
- Token 6 soatdan keyin eskiradi → "⌛️ Bu so'rov eskirgan" xabari.

---

## 4. Bo'lim 2 — 🎧 Musiqa topish

To'rtta kirish usuli, har biri alohida tugma:

| Tugma | Kirish | Texnologiya |
|---|---|---|
| ✍️ Nomi / ijrochisi | matn | iTunes Search API → Deezer API (zaxira) |
| 🎤 Ovozli xabar | voice / audio | ffmpeg → mono WAV (20s) → **Shazam** |
| 🎬 Video orqali | video / animation | videodan audio ajratiladi → **Shazam** |
| 🖼 Rasm orqali | photo | **OCR** (Tesseract) → matn → qidiruv |

### Oqim
1. Usul tanlanadi → tegishli FSM holati o'rnatiladi va so'rov matni chiqadi.
2. Kirish qabul qilinadi → mos animatsiya (👂 tinglayapman → 🧠 aniqlanmoqda → 🔎 qidirilmoqda).
3. Natija:
   - **Aniqlangan bo'lsa** — 🎯 qo'shiq nomi + ijrochisi + ⬇️ yuklash tugmasi.
   - **Qidiruv bo'lsa** — 8 tagacha natija, har biri alohida tugma.
4. Tugma bosilgach: `ytsearch1:"ijrochi - nom"` orqali mp3 yuklanadi va
   `title` / `performer` / `duration` to'ldirilgan holda ❤️ effekti bilan yuboriladi.

### Degradatsiya qoidalari
- `shazamio` yo'q → "⚠️ Ovoz orqali aniqlash moduli o'rnatilmagan" + o'rnatish buyrug'i.
- Tesseract yo'q → "⚠️ Rasmdan matn o'qish moduli o'rnatilmagan, nomini yozing".
- Rasmda matn topilmasa → muqobil taklif bilan xabar.

---

## 5. Bo'lim 3 — ⭕️ Doira video

1. Foydalanuvchi **video**, **animation**, **video note**, **video-document** yoki **havola** yuboradi.
2. Uslub tugmalari chiqadi:

   | Uslub | ffmpeg mantiqi |
   |---|---|
   | ✂️ Kesish (to'ldiradi) | `scale=…:increase, crop=512:512` — eng tabiiy |
   | 🌫 Blur fon | fon xiralashtirilgan nusxa + markazda to'liq kadr (`overlay`) |
   | ⬛️ Qora fon | `scale=…:decrease, pad=512:512:black` |

3. Chiqish: **512×512**, `libx264 baseline`, `yuv420p`, 30 fps, AAC 128k, `+faststart`.
4. Uzun video **birinchi 60 soniyaga** kesiladi (Telegram limiti).
5. `sendVideoNote` + thumbnail + 👍 effekti bilan yuboriladi.
6. **Uslub tugmalari qoladi** — foydalanuvchi bir videoni uch xil uslubda sinab ko'ra oladi (bosilgani ✅ oladi).

---

## 6. Bo'lim 4 — 🎭 Nickname yasash

| Tugma | Natija |
|---|---|
| ✨ Stilli yozuv | ismni 17+ Unicode shriftda (Bold, Script, Fraktur, Double-struck, Small caps, Superscript, Circled, Squared, Fullwidth, Monospace…) + teskari, chizilgan, tagi chizilgan variantlar |
| 💠 Bezakli | `꧁༺ nom ༻꧂`, `「 nom 」`, `★彡 nom 彡★` kabi 20 ta ramka, yarmi stilli shrift bilan |
| 🎮 Gaming | klan prefiks/suffiks + `ツ ࿐ 亗 彡 乂 ™` ramzlari + leet (`Aziz → 4z1z`) |
| 🎲 Tasodifiy | 60 ta so'zdan kombinatsiya: `ShadowSamuraiPro`, `Swift_Viper45`, `Lun4rWarri0r` |

**Talablar:**
- Ism validatsiyasi: faqat lotin harflari/raqamlar, 2–20 belgi; aks holda tushunarli ogohlantirish.
- Har bir variant `<code>` ichida — **bosilsa nusxalanadi**.
- Natija ostida: 🔁 Yana yasash · ✍️ Boshqa so'z · boshqa turlarga tez o'tish · 🏠.
- 🎲 Tasodifiy tur ism so'ramaydi — darhol ishlaydi.
- Bu bo'limda havola yuborilsa — avtomatik yuklovchiga uzatiladi.

---

## 7. 🌍 Ko'p tillilik

- Tillar: **uz** (standart) · **ru** · **en**. Barcha uch lug'atda **bir xil kalitlar** bo'lishi shart.
- Til `/lang`, menyudagi 🌍 tugma yoki reply klaviatura orqali istalgan vaqtda almashadi.
- Til SQLite'da foydalanuvchi bo'yicha saqlanadi; tanlanmaguncha Telegram mijoz tilidan taxmin qilinadi.
- Kalit topilmasa — avtomatik o'zbekchaga qaytadi (hech qachon xato bermaydi).
- Barcha tugmalar, xatolar, animatsiya matnlari va BotFather buyruqlari tarjima qilinadi.
- Yangi til qo'shish: `LANGUAGES` ga bitta qator + `TRANSLATIONS` ga bitta lug'at — boshqa kod o'zgarmaydi.

---

## 8. ✨ Animatsiyalar va effektlar

| Vosita | Qayerda |
|---|---|
| **Loader** — xabar kadrlar bilan yangilanadi (`⠋⠙⠹`, `🌑🌒🌓`, `▁▂▃▄▅`, `🎵🎶🎼`, `◐◓◑◒`, `✨💫⭐️`) | har bir uzoq amal |
| **Foiz chizig'i** `▰▰▰▰▱▱▱▱ 52%` | yuklab olishda (yt-dlp progress hook) |
| **Chat action** (`typing`, `upload_video`, `upload_voice`, `upload_video_note`) | yuborishdan oldin va davomida |
| **Telegram xabar effektlari** 🔥 (video) · ❤️ (audio) · 👍 (doira) · 🎉 (start, nickname) | shaxsiy chatlarda |
| **✅ belgilar** | bosilgan tugmalarda |
| **Kadrma-kadr matn ochilishi** (`reveal`) | kirish ekrani uchun |

---

## 9. 🎨 Brend va assetlar

**Ranglar:** Violet `#7C3AED` → Magenta `#EC4899` → Indigo `#4F46E5` → Cyan `#22D3EE` (aylanma gradient).

**Logotip g'oyasi:** yumaloq burchakli gradientli kvadrat; markazda ochiq aylana (media doirasi),
ichida yumshoq burchakli **play** uchburchagi, aylana atrofida uchta orbitali nuqta —
"**Media**" (kontent) + "**Go**" (harakat, tezlik).

`tools/make_assets.py` skripti Pillow bilan hammasini generatsiya qiladi:

| Fayl | O'lcham | Vazifa |
|---|---|---|
| `logo.png` | 1024×1024 | asosiy logotip (wordmark bilan) |
| `icon.png` | 512×512 | dumaloq avatar (BotFather `/setuserpic`) |
| `logo_wide.png` | 1200×630 | kanal/sayt banneri |
| `intro.gif` | 420×420, 30 kadr | `/start` animatsiyasi (zaxira) |
| `intro.mp4` | 420×420, ~100 KB | `/start` animatsiyasi (asosiy — yengil va sifatli) |

Intro animatsiyasi: harakatlanuvchi gradient, "nafas oluvchi" logotip, orbitali nuqtalar,
almashinuvchi taglavhalar va musiqa ekvalayzeri.

---

## 10. 🏗 Arxitektura talablari

```
config.py      →  .env dan barcha sozlamalar, bitta manba
core/i18n      →  tarjimalar + t(key, lang, **kwargs)
core/storage   →  SQLite (users, stats) + qisqa callback tokenlari (TTL 6 soat)
core/middleware→  LanguageMiddleware (tilni inject qiladi) + ThrottleMiddleware
core/animations→  Loader, progress_bar, chat action, effektlar
core/ui        →  edit_or_send, refresh_markup, file_id keshi
keyboards/kb   →  barcha klaviaturalar bitta joyda
services/*     →  Telegram'dan mustaqil, sof biznes-mantiq (alohida test qilsa bo'ladi)
handlers/*     →  har bo'lim — alohida Router; `smart` eng oxirida
```

**Qat'iy qoidalar:**
- Barcha bloklovchi amallar (`yt-dlp`, OCR, SQLite) `asyncio.to_thread` yoki subprocess orqali — event loop hech qachon bloklanmaydi.
- Og'ir amallar `asyncio.Semaphore` bilan cheklanadi (yuklash 3, doira video 2).
- Har bir `try` bloki `finally` da faylni tozalaydi.
- Foydalanuvchiga ko'rinadigan har bir matn `i18n` orqali o'tadi — kodda "qattiq" matn qolmaydi.
- Fayl yuborilgach `file_id` keshlanadi (assetlar uchun) — takroriy yuklash bo'lmaydi.

---

## 11. ✅ Qabul qilish mezonlari (tekshirish ro'yxati)

- [ ] `/start` → til tanlash → animatsiya → GIF + tavsif + menyu ko'rinadi.
- [ ] Til almashtirilgach **butun interfeys** darhol yangi tilga o'tadi.
- [ ] Instagram / YouTube / TikTok / Snapchat havolasi tanilib, 6 tugma chiqadi.
- [ ] 🎬 bosilgach video keladi; **keyin** 🎵 bosilsa audio ham keladi; **keyin** 🖼 bosilsa rasm ham keladi — tugmalar joyida turadi.
- [ ] Yuklash paytida foiz chizig'i harakatlanadi.
- [ ] Musiqa: matn, ovoz, video va rasm — to'rt yo'l ham natija beradi yoki tushunarli sabab qaytaradi.
- [ ] Doira video: uch uslub ham 512×512, ≤60s, ovozli chiqadi.
- [ ] 75 soniyalik video 60 soniyaga kesiladi.
- [ ] Nickname: to'rt tur ham ishlaydi, variantlar bosilganda nusxalanadi.
- [ ] Menyuga kirmasdan havola/video/ovoz yuborilsa ham bot to'g'ri javob beradi.
- [ ] ffmpeg / shazamio / tesseract yo'q bo'lsa — bot qulamaydi, tushuntirish beradi.
- [ ] Vaqtinchalik fayllar orqada qolmaydi.
- [ ] Bir foydalanuvchi tugmalarni tez bossa — flood himoyasi ishlaydi, lekin oddiy xabarlar bloklanmaydi.

---

## 12. 🚀 Kelajakdagi kengaytmalar (ixtiyoriy)

- Lokal Bot API server → 2 GB gacha fayl yuborish
- Playlist / kanal bo'yicha ommaviy yuklash
- Video sifatini tanlash (360p / 720p / 1080p / 4K)
- Doira videoning istalgan qismini tanlash (vaqt oralig'i)
- Obuna majburiyati (kanalga a'zolik tekshiruvi)
- Admin panel: statistika, ommaviy xabar yuborish
- Inline rejim: `@MediaGoBot <havola>`
- Sun'iy intellekt bilan matnni qo'shiqqa aylantirish yoki subtitr yasash
