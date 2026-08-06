"""MediaGo — playlistlarda «belgilab o'chirish» uchun tanlov holati.

Foydalanuvchi bir necha yozuvni belgilab, ularni bitta bosishda o'chira oladi.
Tanlov vaqtinchalik (xotirada) saqlanadi: bot qayta ishga tushsa tozalanadi —
bu yerda saqlanishi kerak bo'lgan ma'lumot yo'q.
"""
from __future__ import annotations

import time


class Selection:
    """Foydalanuvchi → belgilangan yozuv id'lari."""

    TTL = 30 * 60  # yarim soatdan keyin unutiladi

    def __init__(self) -> None:
        self._data: dict[int, tuple[float, set[int]]] = {}

    def _fresh(self, user_id: int) -> set[int]:
        stamp, ids = self._data.get(user_id, (0.0, set()))
        if not ids or time.time() - stamp > self.TTL:
            return set()
        return ids

    def get(self, user_id: int) -> set[int]:
        return set(self._fresh(user_id))

    def toggle(self, user_id: int, item_id: int) -> bool:
        """Yozuvni belgilaydi/belgisini oladi. Natija: endi belgilanganmi."""
        ids = self._fresh(user_id)
        if item_id in ids:
            ids.discard(item_id)
            added = False
        else:
            ids.add(item_id)
            added = True
        self._data[user_id] = (time.time(), ids)
        return added

    def set_all(self, user_id: int, item_ids: list[int] | set[int]) -> set[int]:
        ids = {int(i) for i in item_ids}
        self._data[user_id] = (time.time(), ids)
        return ids

    def clear(self, user_id: int) -> None:
        self._data.pop(user_id, None)
