"""
MediaGo — eski SQLite bazasidan yangi bazaga (PostgreSQL) xavfsiz ko'chirish.

Nima qiladi:
  • `mediago.db` dagi `users` jadvalini `mg_users` ga ko'chiradi;
  • `stats` dagi yuklamalar sonini saqlab qo'yadi;
  • agar SQLite zaxira bazasi (`mediago_admin.db`) ishlatilgan bo'lsa —
    undagi admin ma'lumotlarini ham PostgreSQL ga o'tkazadi.

Nimaga tegmaydi:
  • eski `mediago.db` fayli **o'zgarmaydi** — faqat o'qiladi;
  • bot ishlashda davom etaveradi, hech qanday funksiya buzilmaydi.

Ishlatish:
    1) .env da DATABASE_URL ni PostgreSQL ga yo'naltiring
    2) python -m alembic upgrade head
    3) python tools/migrate_to_postgres.py            # ko'rib chiqish (quruq yurish)
    4) python tools/migrate_to_postgres.py --apply    # haqiqiy ko'chirish

Takroran ishlatish xavfsiz: mavjud yozuvlar takrorlanmaydi (upsert).
"""
from __future__ import annotations

import argparse
import asyncio
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from config import BASE_DIR, DB_PATH, db_url, uses_postgres  # noqa: E402
from database.base import session_scope, shutdown_db  # noqa: E402
from database.models import (  # noqa: E402
    Ad,
    Channel,
    ReferralEvent,
    Reward,
    Setting,
    User,
)

LEGACY_ADMIN_DB = BASE_DIR / "mediago_admin.db"


def _rows(path: Path, table: str) -> list[dict]:
    if not path.exists():
        return []
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        exists = conn.execute(
            "select name from sqlite_master where type='table' and name=?", (table,)
        ).fetchone()
        if not exists:
            return []
        return [dict(r) for r in conn.execute(f"select * from '{table}'")]
    finally:
        conn.close()


def _ts(value) -> datetime:
    """UNIX vaqt yoki ISO satrni datetime ga aylantiradi."""
    if value is None:
        return datetime.now(timezone.utc)
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(float(value), tz=timezone.utc)
    try:
        parsed = datetime.fromisoformat(str(value))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.now(timezone.utc)


async def migrate(apply: bool) -> int:
    target = db_url()
    print("╔══════════════════════════════════════════════════════════")
    print(f"║  Manba : {DB_PATH.name} (eski bot bazasi, faqat o'qish)")
    if LEGACY_ADMIN_DB.exists() and not uses_postgres():
        print(f"║  Manba : {LEGACY_ADMIN_DB.name} (SQLite zaxira admin bazasi)")
    print(f"║  Maqsad: {target.split('@')[-1]}")
    print(f"║  Rejim : {'HAQIQIY KO' + chr(39) + 'CHIRISH' if apply else 'QURUQ YURISH (o' + chr(39) + 'zgarish saqlanmaydi)'}")
    print("╚══════════════════════════════════════════════════════════\n")

    if not uses_postgres():
        print("⚠️  DATABASE_URL PostgreSQL emas — ko'chirish shu bazaga bajariladi.")
        print("    PostgreSQL uchun .env da DATABASE_URL ni sozlang.\n")

    legacy_users = _rows(DB_PATH, "users")
    legacy_stats = {r["key"]: r["value"] for r in _rows(DB_PATH, "stats")}
    print(f"📥 Eski bazada: {len(legacy_users)} foydalanuvchi, {len(legacy_stats)} statistika kaliti")

    # SQLite zaxirasidan admin ma'lumotlari (agar PostgreSQL ga o'tayotgan bo'lsak)
    extra: dict[str, list[dict]] = {}
    if uses_postgres() and LEGACY_ADMIN_DB.exists():
        for table in ("mg_users", "mg_channels", "mg_ads", "mg_rewards",
                      "mg_referrals", "mg_settings"):
            extra[table] = _rows(LEGACY_ADMIN_DB, table)
        total_extra = sum(len(v) for v in extra.values())
        if total_extra:
            print(f"📥 SQLite zaxirasida: {total_extra} ta admin yozuvi")

    created = updated = skipped = 0

    async with session_scope() as s:
        # ── 1. Foydalanuvchilar ──
        for row in legacy_users:
            uid = int(row["user_id"])
            user = await s.get(User, uid)
            if user is None:
                user = User(
                    id=uid,
                    username=row.get("username"),
                    full_name=row.get("full_name"),
                    lang=row.get("lang"),
                    created_at=_ts(row.get("created_at")),
                    last_seen=_ts(row.get("last_seen")),
                )
                if apply:
                    s.add(user)
                created += 1
            else:
                changed = False
                for field in ("username", "full_name", "lang"):
                    value = row.get(field)
                    if value and getattr(user, field) != value:
                        if apply:
                            setattr(user, field, value)
                        changed = True
                updated += int(changed)
                skipped += int(not changed)

        if apply:
            await s.flush()

        # ── 2. SQLite zaxirasidagi admin ma'lumotlari ──
        if extra:
            for row in extra.get("mg_users", []):
                uid = int(row["id"])
                user = await s.get(User, uid)
                if user is None:
                    user = User(id=uid)
                    if apply:
                        s.add(user)
                    created += 1
                if apply:
                    for field in ("username", "full_name", "lang", "is_banned", "ban_reason",
                                  "downloads", "ads_counter", "referrer_id", "referral_count",
                                  "reward_level"):
                        if row.get(field) is not None:
                            setattr(user, field, row[field])
            if apply:
                await s.flush()

            simple = [
                ("mg_channels", Channel, ("chat_id", "username", "title", "invite_link",
                                          "is_active", "position")),
                ("mg_ads", Ad, ("title", "kind", "text", "file_id", "buttons", "is_active",
                                "mode", "every_n", "chance", "views")),
                ("mg_rewards", Reward, ("threshold", "title", "description", "is_active")),
            ]
            for table, model, fields in simple:
                for row in extra.get(table, []):
                    existing = await s.execute(select(model).where(model.id == row["id"]))
                    if existing.scalar_one_or_none():
                        skipped += 1
                        continue
                    if apply:
                        payload = {f: row.get(f) for f in fields if row.get(f) is not None}
                        if table == "mg_ads" and isinstance(payload.get("buttons"), str):
                            import json
                            payload["buttons"] = json.loads(payload["buttons"] or "[]")
                        s.add(model(id=row["id"], **payload))
                    created += 1

            for row in extra.get("mg_referrals", []):
                exists = await s.execute(
                    select(ReferralEvent.id).where(ReferralEvent.invited_id == row["invited_id"])
                )
                if exists.scalar_one_or_none():
                    skipped += 1
                    continue
                if apply:
                    s.add(ReferralEvent(
                        referrer_id=row["referrer_id"],
                        invited_id=row["invited_id"],
                        created_at=_ts(row.get("created_at")),
                    ))
                created += 1

            for row in extra.get("mg_settings", []):
                setting = await s.get(Setting, row["key"])
                if setting is None:
                    if apply:
                        s.add(Setting(key=row["key"], value=row.get("value")))
                    created += 1
                else:
                    skipped += 1

        # ── 3. Eski statistika (umumiy yuklamalar soni) ──
        legacy_downloads = int(legacy_stats.get("downloads") or 0)
        if legacy_downloads:
            key = "legacy_downloads"
            setting = await s.get(Setting, key)
            if setting is None:
                if apply:
                    s.add(Setting(key=key, value=str(legacy_downloads)))
                created += 1
            elif apply:
                setting.value = str(legacy_downloads)
            print(f"📊 Eski yuklamalar soni saqlandi: {legacy_downloads}")

        if not apply:
            await s.rollback()

    print(f"\n✅ Yangi: {created} · Yangilandi: {updated} · O'tkazib yuborildi: {skipped}")
    if not apply:
        print("\n💡 Hech narsa saqlanmadi. Haqiqiy ko'chirish uchun:")
        print("     python tools/migrate_to_postgres.py --apply")
    else:
        print("\n🎉 Ko'chirish tugadi. Eski mediago.db fayli o'zgartirilmadi —")
        print("   zaxira sifatida saqlab qo'ying.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="MediaGo: SQLite → PostgreSQL ko'chirish")
    parser.add_argument("--apply", action="store_true", help="o'zgarishlarni haqiqatan saqlash")
    args = parser.parse_args()

    if not DB_PATH.exists() and not LEGACY_ADMIN_DB.exists():
        print("⚠️  Ko'chiradigan eski baza topilmadi — hech narsa qilinmadi.")
        return 0

    try:
        return asyncio.run(_run(args.apply))
    except KeyboardInterrupt:
        print("\nBekor qilindi.")
        return 1


async def _run(apply: bool) -> int:
    try:
        return await migrate(apply)
    finally:
        await shutdown_db()


if __name__ == "__main__":
    sys.exit(main())
