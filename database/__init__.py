"""MediaGo — yangi asosiy ma'lumotlar bazasi qatlami (SQLAlchemy Async).

Eski `core/storage.py` (SQLite) o'z holicha ishlashda davom etadi —
bu paket faqat admin panel va yangi imkoniyatlar uchun qo'shildi.
"""
from database.base import Base, get_session, init_db, session_scope, shutdown_db  # noqa: F401
