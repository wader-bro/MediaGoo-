"""
MediaGo — cookies.txt yaratish va tekshirish.

YouTube va Instagram data-markaz (server) IP laridan kelgan so'rovlarni
«robot» deb hisoblaydi. Cookie fayli botni oddiy foydalanuvchi sifatida
tanitadi — serverda musiqa qidiruv ishlashi uchun shu kerak.

ISHLATISH
─────────
  # brauzerdan eksport qilish (kompyuterda)
  python tools/cookies.py --from-browser firefox
  python tools/cookies.py --from-browser chrome

  # mavjud faylni tekshirish (kompyuterda ham, serverda ham)
  python tools/cookies.py --check

  # boshqa joyga saqlash
  python tools/cookies.py --from-browser firefox --out /opt/mediago/cookies.txt

DIQQAT
──────
• Asosiy Google akkauntingizni ISHLATMANG — bot faoliyati uchun akkaunt
  bloklanishi mumkin. Alohida, keraksiz akkaunt oching.
• cookies.txt — parol bilan barobar. U .gitignore da, hech kimga bermang.
• Chrome 127+ da Windowsda eksport ishlamaydi (App-Bound Encryption).
  Firefox ishlatilsin yoki brauzer plaginidan qo'lda eksport qilinsin.
• Brauzerdan eksport qilishda ODDIY oyna kerak — maxfiy oynadagi
  cookie'lar diskka yozilmaydi va eksportga tushmaydi.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import BASE_DIR, COOKIES_PATH  # noqa: E402

DEFAULT_OUT = COOKIES_PATH or (BASE_DIR / "cookies.txt")

# Tekshirish uchun: mashhur, hech qachon o'chmaydigan video
TEST_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
TEST_SEARCH = "ytsearch1:Yulduz Usmonova Alla"

BROWSERS = ("firefox", "chrome", "edge", "brave", "opera", "vivaldi", "chromium", "safari")


def _line(char: str = "─") -> None:
    print(char * 62)


# ─────────────────────────── eksport ────────────────────────────────

def export(browser: str, out: Path, profile: str | None = None) -> bool:
    """Cookie'ni to'g'ridan-to'g'ri brauzer bazasidan o'qib faylga yozadi.

    MUHIM: bu yerda hech qanday sayt ochilmaydi. Ilgari eksportni ishga
    tushirish uchun YouTube havolasi ishlatilardi — lekin login qilingan
    sessiyada YouTube xato beradi va eksport muvaffaqiyatli bo'lsa ham
    "xato" deb ko'rsatilardi. Endi yt-dlp ning cookie moduli to'g'ridan
    to'g'ri chaqiriladi: tarmoqqa umuman chiqmaydi.
    """
    from yt_dlp.cookies import extract_cookies_from_browser

    print(f"🍪 «{browser}» brauzeridan cookie olinmoqda…")
    out.parent.mkdir(parents=True, exist_ok=True)

    try:
        jar = extract_cookies_from_browser(browser, profile)
        jar.save(str(out))
    except Exception as e:
        text = str(e)
        print(f"❌ Eksport qilinmadi: {text[:300]}")
        _line()
        if "DPAPI" in text or "AppBound" in text or "App-Bound" in text:
            print("Chrome 127+ cookie bazasini shifrlaydi — tashqi dastur o'qiy olmaydi.")
            print("Yechim: Firefox ishlating yoki plagin bilan qo'lda eksport qiling.")
        elif "Could not copy" in text or "locked" in text.lower():
            print(f"«{browser}» ochiq — cookie bazasi qulflangan.")
            print("Brauzerni butunlay yoping (tray ikonkasini ham) va qayta urinib ko'ring.")
        else:
            print("Brauzerda kerakli akkauntga login qilganingizni tekshiring.")
        return False

    rows = _entries(out)
    if not rows:
        print("❌ Fayl yaratildi, lekin ichida cookie yo'q.")
        print("   Brauzerda kerakli saytlarga login qilgan bo'lishingiz kerak.")
        return False

    print(f"✅ Saqlandi: {out}  ({len(rows)} ta yozuv)")
    return True


# ─────────────────────────── tekshirish ─────────────────────────────

def _entries(path: Path) -> list[str]:
    try:
        raw = path.read_text("utf-8", errors="ignore")
    except Exception:
        return []
    return [ln for ln in raw.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]


def _parse(path: Path) -> tuple[dict[str, int], set[str]]:
    """(domen -> soni, cookie nomlari)"""
    domains: dict[str, int] = {}
    names: set[str] = set()
    for row in _entries(path):
        parts = row.split("\t")
        if len(parts) < 6:
            continue
        domain = parts[0].lstrip(".")
        domains[domain] = domains.get(domain, 0) + 1
        names.add(parts[5])
    return domains, names


def _probe(url: str, label: str) -> bool:
    """Havolani BOTNING O'Z sozlamalari bilan sinaydi.

    Ya'ni cookie beriladimi-yo'qmi — buni downloader hal qiladi
    (YouTube uchun atayin berilmaydi). Shu sababli sinov natijasi
    botning haqiqiy xulqini aks ettiradi.
    """
    from yt_dlp import YoutubeDL
    from services import downloader as dl

    opts = dl._base_opts(url) | {"skip_download": True, "socket_timeout": 30}
    used = "cookie BILAN" if "cookiefile" in opts else "cookiesiz"
    print(f"🔎 {label} ({used})…")
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        entry = (info.get("entries") or [info])[0] if isinstance(info, dict) else info
        title = (entry.get("title") or entry.get("description") or "—")[:58]
        print(f"   ✅ Ishladi — «{title}»")
        return True
    except Exception as e:
        print(f"   ❌ {str(e).replace(chr(10), ' ')[:200]}")
        return False


def check(path: Path, ig_url: str | None = None) -> bool:
    _line("═")
    print(f"📄 Fayl: {path}")

    if not path.exists():
        print("❌ Fayl mavjud emas.")
        print("   Yaratish: python tools/cookies.py --from-browser firefox")
        return False

    rows = _entries(path)
    if not rows:
        print("❌ Fayl bo'sh.")
        return False

    domains, names = _parse(path)
    print(f"🍪 Yozuvlar: {len(rows)} ta")
    top = sorted(domains.items(), key=lambda kv: -kv[1])[:6]
    print("🌐 Domenlar: " + ", ".join(f"{d} ({n})" for d, n in top))
    _line()

    # ── sessiya cookie'lari joyidami? ──
    ig_ok = "sessionid" in names and "ds_user_id" in names
    yt_ok = bool({"SID", "__Secure-1PSID", "__Secure-3PSID"} & names)

    print(f"🟣 Instagram sessiyasi: {'bor ✅' if ig_ok else 'YO`Q ⚠️  (login qilinmagan)'}")
    print(f"🔴 YouTube sessiyasi:   {'bor (ATAYIN ISHLATILMAYDI)' if yt_ok else 'yo`q'}")
    if yt_ok:
        print("   └─ login qilingan sessiyada YouTube faqat SABR/DRM formatlarini")
        print("      beradi, shuning uchun downloader.COOKIE_SKIP uni chetlab o'tadi.")
    _line()

    # ── botning o'z sozlamalari bilan haqiqiy sinov ──
    from services import downloader as dl
    dl.COOKIES_FILE = str(path)        # «yoqilgan» holatni taqlid qilamiz

    ok = _probe(TEST_SEARCH, "YouTube qidiruv")
    if ig_url:
        ok = _probe(ig_url, "Instagram havola") and ok
    elif ig_ok:
        print("💡 Instagram'ni haqiqiy havolada sinash uchun:")
        print("   python tools/cookies.py --check --url <instagram havolasi>")

    _line("═")
    if ok:
        print("Tayyor. Serverga shu faylni ko'chiring va .env da yozing:")
        print("   COOKIES_FILE=cookies.txt")
    return ok


HINT = """
─────────────────────────────────────────────────────────────
USUL 1 — FIREFOX (avtomatik, tavsiya etiladi)
─────────────────────────────────────────────────────────────
1. Firefox oching (ODDIY oynada — maxfiy oynada emas!)
2. youtube.com ga kirib, alohida akkaunt bilan login qiling
   ⚠️ Asosiy Google akkauntingiz emas!
3. Firefox'ni butunlay yoping
4. python tools/cookies.py --from-browser firefox

Nega oddiy oyna? Maxfiy oynadagi cookie'lar diskka umuman
yozilmaydi — yt-dlp ularni ko'ra olmaydi.

Eksportdan keyin o'sha Firefox profilida YouTube'ni ochmang:
brauzer sessiyani yangilaganda eksport qilingan cookie eskiradi.

─────────────────────────────────────────────────────────────
USUL 2 — QO'LDA, PLAGIN BILAN (Chrome/Edge uchun)
─────────────────────────────────────────────────────────────
1. Brauzerga «Get cookies.txt LOCALLY» plaginini o'rnating
2. MAXFIY (incognito) oyna oching
3. youtube.com ga kirib, alohida akkaunt bilan login qiling
4. O'sha oynada plagin orqali cookies.txt ni eksport qiling
5. Oynani LOGOUT QILMASDAN yoping
   (logout qilsangiz cookie darhol bekor bo'ladi)
6. Faylni loyihaga qo'ying va tekshiring:
       python tools/cookies.py --check

Bu yerda maxfiy oyna to'g'ri: plagin oynadagi cookie'ni
jonli o'qiydi, va sessiya keyin yangilanmaydi.
"""


def main() -> int:
    ap = argparse.ArgumentParser(
        description="MediaGo — cookies.txt yaratish va tekshirish",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=HINT,
    )
    ap.add_argument("--from-browser", metavar="BRAUZER", choices=BROWSERS,
                    help=f"eksport qilinadigan brauzer: {', '.join(BROWSERS)}")
    ap.add_argument("--profile", help="brauzer profili (masalan: Default, Profile 1)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help=f"saqlash yo'li (standart: {DEFAULT_OUT})")
    ap.add_argument("--check", action="store_true", help="mavjud faylni tekshirish")
    ap.add_argument("--url", metavar="HAVOLA", help="tekshirish uchun haqiqiy Instagram havolasi")
    args = ap.parse_args()

    if not args.from_browser and not args.check:
        ap.print_help()
        return 0

    ok = True
    if args.from_browser:
        ok = export(args.from_browser, args.out, args.profile)
        if not ok:
            print(HINT)
            return 1

    if args.check or args.from_browser:
        ok = check(args.out, args.url)
        if not ok:
            print(HINT)

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
