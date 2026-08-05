"""MediaGo — admin: referal tizimi statistikasi, reytingi va mukofotlari."""
from __future__ import annotations

import html
import re

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from admin import keyboards as akb
from admin import texts as T
from admin.filters import IsAdmin
from admin.panel import _reply
from admin.states import RewardForm
from database import repo

router = Router(name="admin.referrals")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

MEDALS = ("🥇", "🥈", "🥉")


def _name(username: str | None, full_name: str | None, uid: int) -> str:
    if username:
        return f"@{html.escape(username)}"
    if full_name:
        return html.escape(full_name[:24])
    return f"<code>{uid}</code>"


async def _view(event: CallbackQuery | Message) -> None:
    enabled = await repo.get_flag("referral_enabled")
    board = list(await repo.leaderboard(10) or [])
    stats = await repo.stats() or {}
    rewards = list(await repo.rewards() or [])

    if board:
        rows = []
        for i, (uid, username, full_name, count) in enumerate(board):
            medal = MEDALS[i] if i < 3 else f"{i + 1}."
            rows.append(f"{medal} {_name(username, full_name, uid)} — <b>{count}</b>")
        board_text = "\n".join(rows) + "\n"
    else:
        board_text = "<i>Hozircha taklif qilinganlar yo'q.</i>\n"

    if rewards:
        rw_rows = [
            f"{'🟢' if r.is_active else '🔴'} <b>{r.threshold}</b> ta → {html.escape(r.title[:30])}"
            for r in rewards
        ]
        rewards_text = "\n".join(rw_rows)
    else:
        rewards_text = "<i>Mukofot belgilanmagan.</i>"

    text = T.REFERRALS.format(
        state=T.state_label(enabled),
        total=stats.get("referrals", 0),
        board=board_text,
        rewards=rewards_text,
    )
    await _reply(event, text, akb.referrals(rewards, enabled))


@router.callback_query(F.data == "adm:refs")
async def cb_refs(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    await _view(callback)


@router.callback_query(F.data == "adm:rf:toggle_all")
async def cb_toggle(callback: CallbackQuery) -> None:
    new = await repo.toggle_flag("referral_enabled")
    await callback.answer("🟢 Yoqildi" if new else "🔴 O'chirildi")
    await _view(callback)


@router.callback_query(F.data == "adm:rf:noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data.startswith("adm:rf:rm:"))
async def cb_remove(callback: CallbackQuery) -> None:
    await repo.delete_reward(int(callback.data.rsplit(":", 1)[1]))
    await callback.answer("🗑 O'chirildi")
    await _view(callback)


@router.callback_query(F.data == "adm:rf:add")
async def cb_add(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(RewardForm.waiting_reward)
    await callback.answer()
    await _reply(callback, T.REWARD_ASK, akb.cancel("adm:refs"))


_SPLIT = re.compile(r"\s*[-–—]\s*")


@router.message(RewardForm.waiting_reward, F.text)
async def on_reward(message: Message, state: FSMContext) -> None:
    parts = _SPLIT.split((message.text or "").strip(), maxsplit=2)
    if len(parts) < 2 or not parts[0].strip().isdigit():
        await message.answer(T.INVALID, reply_markup=akb.cancel("adm:refs"))
        return

    threshold = int(parts[0].strip())
    title = parts[1].strip()[:120]
    description = parts[2].strip() if len(parts) > 2 else None
    if threshold < 1 or not title:
        await message.answer(T.INVALID, reply_markup=akb.cancel("adm:refs"))
        return

    await repo.add_reward(threshold, title, description)
    await state.clear()
    await message.answer(T.REWARD_ADDED.format(title=html.escape(title), threshold=threshold))
    await _view(message)
