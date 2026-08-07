"""MediaGo — Admin panel.

Faqat `ADMIN_IDS` ro'yxatidagi Telegram ID egalari kira oladi.
Barcha router'lar `IsAdmin` filtri bilan himoyalangan.
"""
from aiogram import Router


def setup_admin_router() -> Router:
    from admin import admins, ads, broadcast, channels, panel, referrals, users

    root = Router(name="admin")
    root.include_router(panel.router)
    root.include_router(admins.router)
    root.include_router(channels.router)
    root.include_router(ads.router)
    root.include_router(referrals.router)
    root.include_router(broadcast.router)
    root.include_router(users.router)
    return root
