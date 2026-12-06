import html

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from ..db import Database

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


@router.message(Anketa.name, F.text)
async def anketa_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) > NAME_MAX:
        await message.answer(f"Длинновато, давай до {NAME_MAX} символов.")
        return
    await state.update_data(name=name)
    await state.set_state(Anketa.race)
    await message.answer("Раса и класс? Например: эльф, лучник")


@router.message(Anketa.race, F.text)
async def anketa_race(message: Message, state: FSMContext):
    await state.update_data(race=message.text.strip()[:100])
    await state.set_state(Anketa.bio)
    await message.answer("Пара слов о персонаже: внешность, характер, откуда он.")


@router.message(Anketa.bio, F.text)
async def anketa_bio(message: Message, state: FSMContext, db: Database):
    data = await state.get_data()
    await state.clear()
    db.submit_character(message.chat.id, message.from_user.id, data["name"], data["race"], message.text.strip()[:BIO_MAX])
    await message.answer("Анкета отправлена админам, жди одобрения.")
