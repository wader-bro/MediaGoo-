"""MediaGo — admin panel matnlari.

Admin panelni faqat egasi ko'radi, shuning uchun matnlar o'zbek tilida.
Oddiy foydalanuvchilar ko'radigan matnlar (majburiy obuna, referal, ban)
esa odatdagidek `core/i18n.py` orqali uch tilda beriladi.
"""
from __future__ import annotations

PANEL = (
    "🛡 <b>ADMIN PANEL</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "👤 <b>{name}</b> · <code>{uid}</code>\n"
    "🗄 Baza: <b>{db}</b> {db_state}\n"
    "🕒 <code>{updated}</code>\n\n"
    "👥 Jami foydalanuvchi: <b>{total}</b>\n"
    "🆕 Bugun qo'shilgan: <b>{new_today}</b> · 👋 Bugun kelgan: <b>{active_today}</b>\n"
    "🟢 Faol: <b>{active_day}</b> / 24 soat · <b>{active_week}</b> / 7 kun · <b>{active_month}</b> / 30 kun\n"
    "📥 Yuklama: bugun <b>{downloads_today}</b> · jami <b>{downloads}</b>\n"
    "🔗 Referal: <b>{referrals}</b> · 🚫 Bloklangan: <b>{banned}</b>\n\n"
    "⚙️ Majburiy obuna: {force_sub} · Reklama: {ads} · Referal: {referral}\n\n"
    "👇 Bo'limni tanlang:"
)

STATS = (
    "📊 <b>STATISTIKA</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "🕒 <code>{updated}</code>  ({tz})\n\n"
    "👥 <b>FOYDALANUVCHILAR</b>\n"
    "  Jami: <b>{total}</b>\n"
    "  Faol (bloklanmagan): <b>{alive}</b>\n"
    "  Bloklangan: <b>{banned}</b>\n\n"
    "🆕 <b>YANGI QO'SHILGANLAR</b>\n"
    "  Bugun: <b>{new_today}</b>   <i>(kecha: {new_yesterday})</i>\n"
    "  24 soat: <b>{new_day}</b>\n"
    "  7 kun: <b>{new_week}</b>\n"
    "  30 kun: <b>{new_month}</b>\n\n"
    "👋 <b>FAOLLIK</b>  <i>(botga kirganlar)</i>\n"
    "  Bugun: <b>{active_today}</b>\n"
    "  24 soat: <b>{active_day}</b>\n"
    "  7 kun: <b>{active_week}</b>\n"
    "  30 kun: <b>{active_month}</b>\n\n"
    "📥 <b>YUKLAMALAR</b>\n"
    "  Bugun: <b>{downloads_today}</b>   <i>(kecha: {downloads_yesterday})</i>\n"
    "  24 soat: <b>{downloads_day}</b>\n"
    "  7 kun: <b>{downloads_week}</b>\n"
    "  30 kun: <b>{downloads_month}</b>\n"
    "  Jami: <b>{downloads}</b>\n\n"
    "🔗 <b>REFERAL</b>\n"
    "  Bugun: <b>{referrals_today}</b> · 7 kun: <b>{referrals_week}</b> · "
    "Jami: <b>{referrals}</b>\n\n"
    "📅 <b>SO'NGGI 7 KUN</b>\n"
    "<code>{daily}</code>\n\n"
    "<i>💡 «Bugun» — {tz} bo'yicha yarim tundan hozirgacha.\n"
    "«24 soat» — hozirdan orqaga bir sutka.</i>"
)

DB_DOWN = (
    "⚠️ <b>Baza bilan aloqa yo'q</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Admin panel ishlashi uchun ma'lumotlar bazasi kerak.\n\n"
    "Tekshiring:\n"
    "• <code>.env</code> dagi <code>DATABASE_URL</code>\n"
    "• PostgreSQL server ishlab turibdimi\n"
    "• <code>python -m alembic upgrade head</code> bajarilganmi\n\n"
    "<i>Botning qolgan funksiyalari normal ishlashda davom etmoqda.</i>"
)

NOT_ADMIN = "⛔️ Bu bo'lim faqat administratorlar uchun."

# ─────────────────────────── majburiy obuna ─────────────────────────

CHANNELS = (
    "📢 <b>MAJBURIY OBUNA</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Holat: {state}\n"
    "Kanallar: <b>{count}</b> ta ({active} ta yoqilgan)\n\n"
    "{list}\n"
    "💡 <i>Kanal qo'shish uchun botni o'sha kanalga "
    "<b>administrator</b> qilib qo'ying.</i>"
)

CHANNEL_ASK = (
    "➕ <b>Kanal qo'shish</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Kanal <code>@username</code> yoki ID sini yuboring.\n\n"
    "Masalan:\n"
    "<code>@mediago_news</code>\n"
    "<code>-1001234567890</code>\n\n"
    "⚠️ Bot o'sha kanalda <b>administrator</b> bo'lishi shart —\n"
    "aks holda obunani tekshira olmaydi."
)

CHANNEL_ADDED = "✅ Kanal qo'shildi: <b>{title}</b>"
CHANNEL_ERROR = (
    "❌ Kanalni qo'shib bo'lmadi.\n\n"
    "<code>{err}</code>\n\n"
    "Bot kanalda administrator ekanini tekshiring."
)
CHANNEL_REMOVED = "🗑 Kanal o'chirildi."

# ───────────────────────────── reklamalar ───────────────────────────

ADS = (
    "📣 <b>REKLAMA BOSHQARUVI</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Holat: {state}\n"
    "Reklamalar: <b>{count}</b> ta ({active} ta yoqilgan)\n\n"
    "{list}\n"
    "💡 <i>Reklama foydalanuvchiga yuklamadan keyin ko'rsatiladi.</i>"
)

AD_ASK_TITLE = (
    "➕ <b>Yangi reklama</b>  (1/4)\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Reklama uchun <b>nom</b> yozing (faqat siz ko'rasiz):\n\n"
    "<i>Masalan: Yangi kanal reklamasi</i>"
)

AD_ASK_CONTENT = (
    "📝 <b>Mazmun</b>  (2/4)\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Reklama mazmunini yuboring:\n\n"
    "• <b>Matn</b> — shunchaki yozing\n"
    "• <b>🔗 Havola</b> — matn ichida URL bo'lsa, Telegram sahifa\n"
    "   ko'rinishini (rasm + sarlavha) o'zi chiqaradi\n"
    "• <b>Rasm</b> — rasm + izoh\n"
    "• <b>Video</b> — video + izoh\n"
    "• <b>GIF</b> — animatsiya + izoh\n\n"
    "<i>Misol:</i>\n"
    "<code>🔥 Yangi kanalimizga qo'shiling!\nhttps://t.me/kanalingiz</code>\n\n"
    "<i>HTML formatlash ishlaydi: &lt;b&gt;qalin&lt;/b&gt;, &lt;i&gt;kursiv&lt;/i&gt;</i>"
)

AD_ASK_BUTTONS = (
    "🔘 <b>Tugmalar</b>  (3/4)\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Tugmalarni quyidagi ko'rinishda yuboring —\n"
    "har bir qator alohida tugma:\n\n"
    "<code>Kanalga o'tish - https://t.me/kanal</code>\n"
    "<code>Saytimiz - https://example.com</code>\n\n"
    "Tugma kerak bo'lmasa — <b>O'tkazib yuborish</b> tugmasini bosing.\n"
    "<i>Havolali reklamada tugma o'zi qo'shiladi.</i>"
)

AD_ASK_RULE = (
    "⚙️ <b>Ko'rsatish qoidasi</b>  (4/4)\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Reklama qachon ko'rsatilsin?\n\n"
    "• <b>Har N yuklamada</b> — aniq oraliq bilan\n"
    "• <b>Tasodifiy</b> — belgilangan ehtimol bilan\n\n"
    "👇 Tanlang:"
)

AD_ASK_EVERY = (
    "🔢 Har <b>nechta</b> yuklamadan keyin ko'rsatilsin?\n\n"
    "Raqam yuboring (1–100).\n"
    "<i>Masalan: 3 — har uchinchi yuklamadan keyin</i>"
)

AD_ASK_CHANCE = (
    "🎲 <b>Ehtimolni</b> foizda yuboring (1–100).\n\n"
    "<i>Masalan: 25 — har to'rtinchi yuklamada taxminan bir marta</i>"
)

AD_CREATED = "✅ Reklama yaratildi va <b>yoqildi</b>."
AD_DELETED = "🗑 Reklama o'chirildi."

AD_CARD = (
    "📣 <b>{title}</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "🆔 ID: <code>{id}</code>\n"
    "📦 Tur: <b>{kind}</b>\n"
    "🔘 Tugmalar: <b>{buttons}</b> ta\n"
    "⚙️ Qoida: <b>{rule}</b>\n"
    "👁 Ko'rsatilgan: <b>{views}</b> marta\n"
    "🔌 Holat: {state}\n\n"
    "👇 Amalni tanlang:"
)

# ────────────────────────────── referal ─────────────────────────────

REFERRALS = (
    "🔗 <b>REFERAL TIZIMI</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Holat: {state}\n"
    "Jami taklif qilinganlar: <b>{total}</b>\n\n"
    "🏆 <b>Reyting (TOP-10)</b>\n"
    "{board}\n"
    "🎁 <b>Mukofotlar</b>\n"
    "{rewards}"
)

REWARD_ASK = (
    "🎁 <b>Mukofot qo'shish</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Quyidagi ko'rinishda yuboring:\n\n"
    "<code>10 - Premium kirish - 10 kishi taklif qilganlarga</code>\n\n"
    "Ya'ni: <b>soni - nomi - tavsifi</b>\n"
    "<i>(tavsif ixtiyoriy)</i>"
)

REWARD_ADDED = "✅ Mukofot qo'shildi: <b>{title}</b> ({threshold} ta taklif)"

# ───────────────────────────── broadcast ────────────────────────────

BROADCAST_ASK = (
    "📨 <b>OMMAVIY XABAR</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Yubormoqchi bo'lgan xabarni menga yuboring.\n\n"
    "Qo'llab-quvvatlanadi: matn · rasm · video · GIF · audio · hujjat\n"
    "<i>Xabar barcha foydalanuvchilarga aynan shu ko'rinishda boradi.</i>"
)

BROADCAST_CONFIRM = (
    "📨 <b>Tasdiqlang</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Xabar <b>{total}</b> ta foydalanuvchiga yuboriladi.\n"
    "Taxminiy vaqt: <b>{eta}</b>\n\n"
    "⚠️ Bu amalni to'xtatib bo'lmaydi. Davom etamizmi?"
)

BROADCAST_PROGRESS = (
    "📨 <b>Yuborilmoqda…</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "{bar}\n\n"
    "✅ Yuborildi: <b>{sent}</b>\n"
    "🚫 Bloklagan: <b>{blocked}</b>\n"
    "❌ Xato: <b>{failed}</b>\n"
    "📊 Jami: <b>{total}</b>"
)

BROADCAST_DONE = (
    "✅ <b>Ommaviy xabar yakunlandi</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "✅ Yetkazildi: <b>{sent}</b>\n"
    "🚫 Botni bloklaganlar: <b>{blocked}</b>\n"
    "❌ Xatolar: <b>{failed}</b>\n"
    "📊 Jami: <b>{total}</b>\n"
    "⏱ Davom etdi: <b>{elapsed}</b>"
)

BROADCAST_EMPTY = "⚠️ Yuboriladigan foydalanuvchi yo'q."

# ─────────────────────────── foydalanuvchilar ───────────────────────

USERS = (
    "👥 <b>FOYDALANUVCHILAR</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "👥 Jami: <b>{total}</b>\n"
    "🚫 Bloklangan: <b>{banned}</b>\n\n"
    "{banned_list}\n"
    "👇 Amalni tanlang:"
)

USER_LIST = (
    "📋 <b>BARCHA FOYDALANUVCHILAR</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "👥 Jami: <b>{total}</b> · 📄 {page}/{pages}-sahifa\n"
    "<i>Eng yangi qo'shilganlar birinchi.</i>\n\n"
    "{rows}\n"
    "💡 <i>Batafsil ma'lumot uchun foydalanuvchini bosing.</i>"
)

USER_LIST_EMPTY = (
    "📋 <b>BARCHA FOYDALANUVCHILAR</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Hozircha bironta foydalanuvchi yo'q."
)

USER_ASK_BAN = (
    "🚫 <b>Bloklash</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Foydalanuvchi ID sini yoki @username ini yuboring.\n"
    "Sabab yozmoqchi bo'lsangiz — ikki nuqtadan keyin:\n\n"
    "<code>123456789</code>\n"
    "<code>@user : spam yuborgani uchun</code>"
)

USER_ASK_UNBAN = (
    "✅ <b>Blokdan chiqarish</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Foydalanuvchi ID sini yoki @username ini yuboring."
)

USER_ASK_LOOKUP = (
    "🔍 <b>Foydalanuvchini topish</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "ID yoki @username yuboring."
)

USER_CARD = (
    "👤 <b>{name}</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "🆔 ID: <code>{id}</code>\n"
    "🔗 Username: {username}\n"
    "🌍 Til: <b>{lang}</b>\n"
    "📥 Yuklamalar: <b>{downloads}</b>\n"
    "🔗 Takliflari: <b>{referrals}</b>\n"
    "👥 Taklif qilgan: {referrer}\n"
    "📅 Qo'shilgan: <b>{created}</b>\n"
    "🕐 Oxirgi faollik: <b>{last_seen}</b>\n"
    "🔌 Holat: {state}"
)

USER_NOT_FOUND = "😕 Bunday foydalanuvchi topilmadi."
USER_BANNED = "🚫 <b>{name}</b> bloklandi."
USER_UNBANNED = "✅ <b>{name}</b> blokdan chiqarildi."
USER_SELF = "⚠️ O'zingizni bloklay olmaysiz."
USER_ADMIN = "⚠️ Administratorni bloklab bo'lmaydi."

# ────────────────────────────── adminlar ────────────────────────────

ADMINS = (
    "🛡 <b>ADMINLAR</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Jami: <b>{count}</b> ta  <i>(asosiy: {owners} · qo'shilgan: {extra})</i>\n\n"
    "{list}\n"
    "👑 — <code>.env</code> dagi asosiy admin, olib tashlab bo'lmaydi.\n"
    "🛡 — panel orqali qo'shilgan admin, 🗑 tugmasi bilan olib tashlanadi.\n\n"
    "💡 <i>Admin botning barcha imkoniyatlariga ega bo'ladi: statistika,\n"
    "ommaviy xabar, bloklash, reklama va sozlamalar.</i>"
)

ADMIN_ASK = (
    "➕ <b>YANGI ADMIN</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Kimni admin qilmoqchisiz? Yuboring:\n\n"
    "• <code>@username</code>\n"
    "• yoki raqamli <b>ID</b> — masalan <code>123456789</code>\n\n"
    "💡 <i>@username bo'yicha topish uchun u kamida bir marta\n"
    "botga <b>/start</b> bergan bo'lishi kerak. Aks holda ID yuboring —\n"
    "ID har doim ishlaydi.</i>"
)

ADMIN_ADDED = "✅ <b>{name}</b> (<code>{id}</code>) endi admin.\n\n<i>Unga /admin buyrug'i ochildi.</i>"
ADMIN_REMOVED = "🗑 <b>{name}</b> adminlikdan olib tashlandi."
ADMIN_EXISTS = "ℹ️ <b>{name}</b> allaqachon admin."
ADMIN_OWNER_LOCKED = "⚠️ Asosiy adminni (<code>.env</code>) paneldan olib bo'lmaydi."
ADMIN_SELF_REMOVE = "⚠️ O'zingizni adminlikdan olib tashlay olmaysiz."
ADMIN_NOT_FOUND = (
    "😕 <b>Topilmadi</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Bunday <code>@username</code> li foydalanuvchi bazada yo'q.\n\n"
    "💡 U botga <b>/start</b> bermagan bo'lishi mumkin.\n"
    "Uning raqamli <b>ID</b> sini yuboring — ID har doim ishlaydi."
)
ADMIN_NOTIFY = (
    "🛡 <b>Sizga admin huquqi berildi</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Endi /admin buyrug'i orqali boshqaruv paneliga kira olasiz."
)
ADMIN_DB_DOWN = (
    "⚠️ <b>Baza ishlamayapti</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Admin qo'shish mumkin, lekin u <b>saqlanmaydi</b> — bot qayta ishga\n"
    "tushganda yo'qoladi. Doimiy qilish uchun <code>.env</code> dagi\n"
    "<code>ADMIN_IDS</code> ga ham yozib qo'ying."
)

# ───────────────────────────── sozlamalar ───────────────────────────

SETTINGS = (
    "⚙️ <b>SOZLAMALAR</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "📢 Majburiy obuna: {force_sub}\n"
    "📣 Reklama: {ads}\n"
    "🔗 Referal tizimi: {referral}\n"
    "🔧 Texnik ish rejimi: {maintenance}\n\n"
    "🗄 Baza: <b>{db}</b>\n"
    "📁 Fayl limiti: <b>{limit} MB</b>\n"
    "🛡 Adminlar: <b>{admins}</b> ta\n\n"
    "💡 <i>Tugmani bosib yoqing yoki o'chiring.</i>"
)

ON = "🟢 <b>Yoqilgan</b>"
OFF = "🔴 <b>O'chirilgan</b>"

CANCELLED = "✖️ Bekor qilindi."
INVALID = "⚠️ Noto'g'ri format. Qaytadan urinib ko'ring."


def state_label(value: bool) -> str:
    return ON if value else OFF
