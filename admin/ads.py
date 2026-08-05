"""MediaGo — admin: reklamalarni yaratish, tahrirlash, o'chirish va sozlash."""
from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from admin import keyboards as akb
from admin import texts as T
from admin.filters import IsAdmin
from admin.panel import _reply
from admin.states import AdForm
from database import repo
from database.models import AdKind, AdMode
from services.ads import find_url, parse_buttons, render_ad

router = Router(name="admin.ads")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

KIND_LABEL = {
    AdKind.text: "📝 Matn",
    AdKind.photo: "🖼 Rasm",
    AdKind.video: "🎬 Video",
    AdKind.animation: "🎞 GIF",
    AdKind.link: "🔗 Havola (preview bilan)",
}


def _rule_label(ad) -> str:
    if ad.mode == AdMode.every:
        return f"har {ad.every_n} yuklamada"
    return f"tasodifiy · {ad.chance}%"


# ────────────────────────────── ro'yxat ─────────────────────────────

async def _view(event: CallbackQuery | Message) -> None:
    items = list(await repo.ads() or [])
    enabled = await repo.get_flag("ads_enabled")
    active = sum(1 for a in items if a.is_active)

    if items:
        lines = []
        for ad in items:
            mark = "🟢" if ad.is_active else "🔴"
            lines.append(
                f"{mark} <b>{html.escape((ad.title or '—')[:34])}</b>\n"
                f"     {KIND_LABEL.get(ad.kind, '📝')} · {_rule_label(ad)} · 👁 {ad.views}"
            )
        listing = "\n".join(lines) + "\n"
    else:
        listing = "<i>Hozircha reklama yo'q.</i>\n"

    await _reply(
        event,
        T.ADS.format(state=T.state_label(enabled), count=len(items), active=active, list=listing),
        akb.ads(items, enabled),
    )


@router.callback_query(F.data == "adm:ads")
async def cb_ads(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    await _view(callback)


@router.callback_query(F.data == "adm:ad:toggle_all")
async def cb_toggle_all(callback: CallbackQuery) -> None:
    new = await repo.toggle_flag("ads_enabled")
    await callback.answer("🟢 Reklama yoqildi" if new else "🔴 O'chirildi")
    await _view(callback)


# ──────────────────────────── bitta reklama ─────────────────────────

async def _card(event: CallbackQuery, ad_id: int) -> None:
    ad = await repo.get_ad(ad_id)
    if ad is None:
        await _view(event)
        return
    text = T.AD_CARD.format(
        title=html.escape(ad.title or "—"),
        id=ad.id,
        kind=KIND_LABEL.get(ad.kind, "📝 Matn"),
        buttons=sum(len(row) for row in (ad.buttons or [])),
        rule=_rule_label(ad),
        views=ad.views,
        state=T.state_label(ad.is_active),
    )
    await _reply(event, text, akb.ad_card(ad))


@router.callback_query(F.data.startswith("adm:ad:open:"))
async def cb_open(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    await _card(callback, int(callback.data.rsplit(":", 1)[1]))


@router.callback_query(F.data.startswith("adm:ad:tg:"))
async def cb_toggle(callback: CallbackQuery) -> None:
    ad_id = int(callback.data.rsplit(":", 1)[1])
    new = await repo.toggle_ad(ad_id)
    await callback.answer("🟢 Yoqildi" if new else "🔴 O'chirildi")
    await _card(callback, ad_id)


@router.callback_query(F.data.startswith("adm:ad:preview:"))
async def cb_preview(callback: CallbackQuery) -> None:
    ad_id = int(callback.data.rsplit(":", 1)[1])
    ad = await repo.get_ad(ad_id)
    await callback.answer()
    if ad is None or callback.message is None:
        return
    await callback.message.answer("👁 <b>Ko'rinishi:</b>")
    await render_ad(callback.message, ad, count_view=False)


@router.callback_query(F.data.startswith("adm:ad:del:"))
async def cb_delete_ask(callback: CallbackQuery) -> None:
    ad_id = int(callback.data.rsplit(":", 1)[1])
    await callback.answer()
    await _reply(callback, "🗑 <b>Reklamani o'chirasizmi?</b>\n\nBu amalni qaytarib bo'lmaydi.",
                 akb.confirm_delete(ad_id))


@router.callback_query(F.data.startswith("adm:ad:delyes:"))
async def cb_delete(callback: CallbackQuery) -> None:
    await repo.delete_ad(int(callback.data.rsplit(":", 1)[1]))
    await callback.answer(T.AD_DELETED)
    await _view(callback)


# ─────────────────────── yangi reklama yaratish ─────────────────────

@router.callback_query(F.data == "adm:ad:new")
async def cb_new(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(AdForm.waiting_title)
    await callback.answer()
    await _reply(callback, T.AD_ASK_TITLE, akb.cancel("adm:ads"))


@router.message(AdForm.waiting_title, F.text)
async def on_title(message: Message, state: FSMContext) -> None:
    await state.update_data(title=(message.text or "").strip()[:120])
    await state.set_state(AdForm.waiting_content)
    await message.answer(T.AD_ASK_CONTENT, reply_markup=akb.cancel("adm:ads"))


def _extract_content(message: Message) -> tuple[AdKind, str | None, str | None]:
    """Xabardan reklama mazmunini ajratadi: (tur, matn, file_id).

    Matnda havola bo'lsa — tur `link` bo'ladi va reklama Telegram sahifa
    ko'rinishi (preview) bilan yuboriladi.
    """
    if message.photo:
        return AdKind.photo, message.html_text if message.caption else None, message.photo[-1].file_id
    if message.video:
        return AdKind.video, message.html_text if message.caption else None, message.video.file_id
    if message.animation:
        return AdKind.animation, message.html_text if message.caption else None, message.animation.file_id

    text = message.html_text
    if find_url(message.text or ""):
        return AdKind.link, text, None
    return AdKind.text, text, None


@router.message(AdForm.waiting_content, F.text | F.photo | F.video | F.animation)
async def on_content(message: Message, state: FSMContext) -> None:
    kind, text, file_id = _extract_content(message)
    if kind == AdKind.text and not (text or "").strip():
        await message.answer(T.INVALID, reply_markup=akb.cancel("adm:ads"))
        return
    await state.update_data(kind=kind.value, text=text, file_id=file_id)
    await state.set_state(AdForm.waiting_buttons)
    await message.answer(T.AD_ASK_BUTTONS, reply_markup=akb.skip_buttons())


@router.callback_query(AdForm.waiting_buttons, F.data == "adm:ad:nobuttons")
async def cb_no_buttons(callback: CallbackQuery, state: FSMContext) -> None:
    # URL reklamasi bo'lsa — havolani ochadigan tugmani o'zimiz qo'shamiz
    data = await state.get_data()
    buttons: list = []
    if data.get("kind") == AdKind.link.value:
        url = find_url(data.get("text") or "")
        if url:
            buttons = [[{"text": "🔗 Ochish", "url": url}]]

    await state.update_data(buttons=buttons)
    await state.set_state(AdForm.waiting_rule)
    await callback.answer("🔗 Havola tugmasi qo'shildi" if buttons else None)
    await _reply(callback, T.AD_ASK_RULE, akb.ad_rule("new"))


@router.message(AdForm.waiting_buttons, F.text)
async def on_buttons(message: Message, state: FSMContext) -> None:
    buttons = parse_buttons(message.text or "")
    if not buttons:
        await message.answer(
            T.INVALID + "\n\n<i>Format:</i> <code>Matn - https://havola</code>",
            reply_markup=akb.skip_buttons(),
        )
        return
    await state.update_data(buttons=buttons)
    await state.set_state(AdForm.waiting_rule)
    await message.answer(T.AD_ASK_RULE, reply_markup=akb.ad_rule("new"))


@router.callback_query(F.data.startswith("adm:ad:mode:"))
async def cb_mode(callback: CallbackQuery, state: FSMContext) -> None:
    _, _, _, target, mode = callback.data.split(":")
    await state.update_data(mode=mode, ad_id=None if target == "new" else int(target))
    await state.set_state(AdForm.waiting_rule)
    await callback.answer()
    await _reply(
        callback,
        T.AD_ASK_EVERY if mode == "every" else T.AD_ASK_CHANCE,
        akb.cancel("adm:ads"),
    )


@router.message(AdForm.waiting_rule, F.text)
async def on_rule(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit() or not (1 <= int(raw) <= 100):
        await message.answer(T.INVALID, reply_markup=akb.cancel("adm:ads"))
        return

    value = int(raw)
    data = await state.get_data()
    mode = AdMode(data.get("mode", "every"))
    every_n = value if mode == AdMode.every else int(data.get("every_n", 3))
    chance = value if mode == AdMode.random else int(data.get("chance", 25))

    # mavjud reklamaning qoidasini o'zgartirish
    if data.get("ad_id"):
        await repo.update_ad(int(data["ad_id"]), mode=mode, every_n=every_n, chance=chance)
        await state.clear()
        await message.answer("✅ Qoida yangilandi.")
        await _view(message)
        return

    ad = await repo.create_ad(
        title=data.get("title", "Reklama"),
        kind=AdKind(data.get("kind", "text")),
        text=data.get("text"),
        file_id=data.get("file_id"),
        buttons=data.get("buttons") or [],
        mode=mode,
        every_n=every_n,
        chance=chance,
    )
    await state.clear()
    if ad is None:
        await message.answer("❌ Reklamani saqlab bo'lmadi.")
    else:
        await message.answer(T.AD_CREATED)
    await _view(message)


# ─────────────────────── mavjud reklamani tahrirlash ────────────────

@router.callback_query(F.data.startswith("adm:ad:edit:"))
async def cb_edit(callback: CallbackQuery, state: FSMContext) -> None:
    ad_id = int(callback.data.rsplit(":", 1)[1])
    await state.set_state(AdForm.editing_content)
    await state.update_data(ad_id=ad_id)
    await callback.answer()
    await _reply(callback, T.AD_ASK_CONTENT, akb.cancel(f"adm:ad:open:{ad_id}"))


@router.message(AdForm.editing_content, F.text | F.photo | F.video | F.animation)
async def on_edit_content(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    ad_id = int(data.get("ad_id") or 0)
    kind, text, file_id = _extract_content(message)
    await repo.update_ad(ad_id, kind=kind, text=text, file_id=file_id)
    await state.clear()
    await message.answer("✅ Reklama mazmuni yangilandi.")
    await _view(message)


@router.callback_query(F.data.startswith("adm:ad:rule:"))
async def cb_rule(callback: CallbackQuery, state: FSMContext) -> None:
    ad_id = int(callback.data.rsplit(":", 1)[1])
    await state.clear()
    await callback.answer()
    await _reply(callback, T.AD_ASK_RULE, akb.ad_rule(ad_id))
