import html

from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..db import Database
from ..utils import is_admin

router = Router()

NAME_MAX = 40
BIO_MAX = 1000


class Anketa(StatesGroup):
    name = State()
    race = State()
    bio = State()


@router.message(Command("cancel"), StateFilter("*"))
async def cmd_cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        return
    await state.clear()
    await message.answer("Ок, отменил.")


@router.message(Command("anketa"))
async def cmd_anketa(message: Message, state: FSMContext, db: Database):
    char = db.get_character(message.chat.id, message.from_user.id)
    if char and char["status"] == "approved":
        await message.answer(
            f"У тебя уже есть персонаж: {html.escape(char['name'])}. "
            "Если хочешь другого, попроси админа удалить этого."
        )
        return
    await state.set_state(Anketa.name)
    await message.answer("Заполняем анкету. Как зовут персонажа?\n(/cancel - отмена)")


@router.message(Anketa.name, F.text, ~F.text.startswith("/"))
async def anketa_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) > NAME_MAX:
        await message.answer(f"Длинновато, давай до {NAME_MAX} символов.")
        return
    await state.update_data(name=name)
    await state.set_state(Anketa.race)
    await message.answer("Раса и класс? Например: эльф, лучник")


@router.message(Anketa.race, F.text, ~F.text.startswith("/"))
async def anketa_race(message: Message, state: FSMContext):
    await state.update_data(race=message.text.strip()[:100])
    await state.set_state(Anketa.bio)
    await message.answer("Пара слов о персонаже: внешность, характер, откуда он.")


def review_keyboard(char_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Принять", callback_data=f"char:approve:{char_id}"),
        InlineKeyboardButton(text="❌ Отклонить", callback_data=f"char:reject:{char_id}"),
    ]])


def card(char) -> str:
    return (
        f"<b>{html.escape(char['name'])}</b>\n"
        f"{html.escape(char['race'])}\n\n"
        f"{html.escape(char['bio'])}"
    )


@router.message(Anketa.bio, F.text, ~F.text.startswith("/"))
async def anketa_bio(message: Message, state: FSMContext, db: Database):
    data = await state.get_data()
    await state.clear()
    char_id = db.submit_character(
        message.chat.id, message.from_user.id, data["name"], data["race"], message.text.strip()[:BIO_MAX]
    )
    char = db.get_character_by_id(char_id)
    await message.answer(
        f"Новая анкета от {html.escape(message.from_user.full_name)}:\n\n{card(char)}\n\nАдмины, решайте)",
        reply_markup=review_keyboard(char_id),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("char:"))
async def review_callback(call: CallbackQuery, bot: Bot, db: Database):
    _, action, char_id = call.data.split(":")
    char = db.get_character_by_id(int(char_id))
    if not char or char["chat_id"] != call.message.chat.id:
        await call.answer("Анкета не найдена", show_alert=True)
        return
    if not await is_admin(bot, call.message.chat.id, call.from_user.id):
        await call.answer("Это решают админы", show_alert=True)
        return
    if char["status"] != "pending":
        await call.answer("Уже рассмотрено")
        return
    status = "approved" if action == "approve" else "rejected"
    db.set_character_status(char["id"], status)
    verdict = "✅ Принята" if status == "approved" else "❌ Отклонена"
    await call.message.edit_text(
        f"{card(char)}\n\n{verdict} ({html.escape(call.from_user.full_name)})", parse_mode="HTML"
    )
    await call.answer()


STATUS_TEXT = {"pending": "на проверке", "approved": "принят", "rejected": "отклонён"}


@router.message(Command("me"))
async def cmd_me(message: Message, db: Database):
    char = db.get_character(message.chat.id, message.from_user.id)
    if not char:
        await message.answer("У тебя пока нет персонажа. Заполни анкету: /anketa")
        return
    await message.answer(f"{card(char)}\n\nСтатус: {STATUS_TEXT[char['status']]}", parse_mode="HTML")


@router.message(Command("pending"))
async def cmd_pending(message: Message, bot: Bot, db: Database):
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Только для админов.")
        return
    chars = db.pending_characters(message.chat.id)
    if not chars:
        await message.answer("Новых анкет нет.")
        return
    for char in chars:
        await message.answer(card(char), reply_markup=review_keyboard(char["id"]), parse_mode="HTML")
