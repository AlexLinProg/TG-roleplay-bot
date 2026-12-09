import html
from itertools import groupby

from aiogram import Bot, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..db import Database
from ..utils import is_admin

router = Router()


@router.message(Command("locations"))
async def cmd_locations(message: Message, db: Database):
    locs = db.get_locations(message.chat.id)
    if not locs:
        await message.answer("Локаций пока нет. Админ может добавить: /addlocation Таверна - тёплое место")
        return
    lines = [f"<b>{html.escape(l['name'])}</b>" + (f" - {html.escape(l['description'])}" if l["description"] else "")
             for l in locs]
    await message.answer("🗺 Локации:\n" + "\n".join(lines), parse_mode="HTML")


@router.message(Command("addlocation"))
async def cmd_addlocation(message: Message, command: CommandObject, bot: Bot, db: Database):
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Только для админов.")
        return
    name, _, desc = (command.args or "").partition(" - ")
    name = name.strip()[:40]
    if not name:
        await message.answer("Формат: /addlocation Таверна - тёплое место")
        return
    db.add_location(message.chat.id, name, desc.strip()[:300])
    await message.answer(f"Локация «{html.escape(name)}» добавлена.", parse_mode="HTML")


@router.message(Command("go"))
async def cmd_go(message: Message, command: CommandObject, db: Database):
    char = db.approved_character(message.chat.id, message.from_user.id)
    if not char:
        await message.answer("Сначала нужен принятый персонаж: /anketa")
        return
    loc = db.find_location(message.chat.id, (command.args or "").strip())
    if not loc:
        await message.answer("Нет такой локации. Список: /locations")
        return
    db.move_character(char["id"], loc["name"])
    await message.answer(
        f"🚶 {html.escape(char['name'])} отправляется в «{html.escape(loc['name'])}»", parse_mode="HTML"
    )


@router.message(Command("where"))
async def cmd_where(message: Message, db: Database):
    chars = db.characters_by_location(message.chat.id)
    if not chars:
        await message.answer("Персонажей пока нет.")
        return
    lines = []
    for location, group in groupby(chars, key=lambda c: c["location"]):
        names = ", ".join(html.escape(c["name"]) for c in group)
        lines.append(f"<b>{html.escape(location or 'неизвестно где')}</b>: {names}")
    await message.answer("\n".join(lines), parse_mode="HTML")
