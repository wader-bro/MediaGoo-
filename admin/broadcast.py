"""MediaGo — admin: barcha foydalanuvchilarga ommaviy xabar yuborish."""
from __future__ import annotations

import asyncio
import contextlib
import time

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from admin import keyboards as akb
from admin import texts as T
from admin.filters import IsAdmin
from admin.panel import _reply
from admin.states import BroadcastForm
from core.animations import progress_bar
from database import repo

router = Router(name="admin.broadcast")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

# Telegram cheklovi: sekundiga ~30 xabar. Xavfsiz tezlik — 20/sek.
RATE = 20
PAUSE = 1 / RATE


@router.callback_query(F.data == "adm:cast")
async def cb_cast(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(BroadcastForm.waiting_message)
    await callback.answer()
    await _reply(callback, T.BROADCAST_ASK, akb.cancel("adm:home"))


@router.message(BroadcastForm.waiting_message)
async def on_message(message: Message, state: FSMContext) -> None:
    ids = await repo.all_user_ids() or []
    if not ids:
        await state.clear()
        await message.answer(T.BROADCAST_EMPTY, reply_markup=akb.back())
        return

    await state.update_data(from_chat_id=message.chat.id, message_id=message.message_id)
    await state.set_state(BroadcastForm.confirming)

    eta = len(ids) / RATE
    eta_text = f"{eta / 60:.1f} daqiqa" if eta >= 60 else f"{eta:.0f} soniya"
    await message.answer(
        T.BROADCAST_CONFIRM.format(total=len(ids), eta=eta_text),
        reply_markup=akb.broadcast_confirm(),
    )


@router.callback_query(BroadcastForm.confirming, F.data == "adm:cast:go")
async def cb_go(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    await state.clear()
    await callback.answer("🚀 Boshlandi")

    from_chat_id = data.get("from_chat_id")
    message_id = data.get("message_id")
    if not from_chat_id or not message_id:
        return

    ids = await repo.all_user_ids() or []
    total = len(ids)
    status = await callback.message.answer(
        T.BROADCAST_PROGRESS.format(bar=progress_bar(0), sent=0, blocked=0, failed=0, total=total)
    )

    log_id = await repo.start_broadcast(callback.from_user.id, f"#{message_id}", total)
    sent = blocked = failed = 0
    started = time.monotonic()

    for index, user_id in enumerate(ids, 1):
        try:
            await bot.copy_message(chat_id=user_id, from_chat_id=from_chat_id, message_id=message_id)
            sent += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
            with contextlib.suppress(Exception):
                await bot.copy_message(chat_id=user_id, from_chat_id=from_chat_id, message_id=message_id)
                sent += 1
        except TelegramForbiddenError:
            blocked += 1          # foydalanuvchi botni bloklagan
        except Exception:
            failed += 1

        # har 25 tada holatni yangilaymiz
        if index % 25 == 0 or index == total:
            with contextlib.suppress(Exception):
                await status.edit_text(
                    T.BROADCAST_PROGRESS.format(
                        bar=progress_bar(index * 100 / total),
                        sent=sent, blocked=blocked, failed=failed, total=total,
                    )
                )
        await asyncio.sleep(PAUSE)

    elapsed = time.monotonic() - started
    elapsed_text = f"{elapsed / 60:.1f} daqiqa" if elapsed >= 60 else f"{elapsed:.0f} soniya"

    if log_id:
        await repo.finish_broadcast(log_id, sent, failed, blocked)

    with contextlib.suppress(Exception):
        await status.edit_text(
            T.BROADCAST_DONE.format(
                sent=sent, blocked=blocked, failed=failed, total=total, elapsed=elapsed_text
            ),
            reply_markup=akb.back(),
        )
