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


PARTS = ["утро", "день", "вечер", "ночь"]
PART_ICONS = ["🌅", "☀️", "🌇", "🌙"]


def world_time_text(day: int, part: int) -> str:
    return f"{PART_ICONS[part]} День {day}, {PARTS[part]}"


def shift(day: int, part: int, steps: int) -> tuple[int, int]:
    total = (day - 1) * 4 + part + steps
    return total // 4 + 1, total % 4


@router.message(Command("time"))
async def cmd_time(message: Message, db: Database):
    await message.answer(world_time_text(*db.get_world(message.chat.id)))


@router.message(Command("advance"))
async def cmd_advance(message: Message, command: CommandObject, bot: Bot, db: Database):
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Только для админов.")
        return
    arg = (command.args or "1").strip()
    if not arg.isdigit() or not 1 <= int(arg) <= 40:
        await message.answer("Сколько частей суток промотать? Например /advance 2 (от 1 до 40)")
        return
    day, part = shift(*db.get_world(message.chat.id), int(arg))
    db.set_world(message.chat.id, day, part)
    await message.answer(f"Время идёт...\n{world_time_text(day, part)}")


@router.message(Command("settime"))
async def cmd_settime(message: Message, command: CommandObject, bot: Bot, db: Database):
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Только для админов.")
        return
    parts = (command.args or "").lower().split()
    if len(parts) != 2 or not parts[0].isdigit() or parts[1] not in PARTS or int(parts[0]) < 1:
        await message.answer("Формат: /settime 3 вечер (утро, день, вечер или ночь)")
        return
    day, part = int(parts[0]), PARTS.index(parts[1])
    db.set_world(message.chat.id, day, part)
    await message.answer(world_time_text(day, part))
