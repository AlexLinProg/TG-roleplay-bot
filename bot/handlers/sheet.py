import html

from aiogram import Bot, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..db import Database
from ..utils import is_admin

router = Router()


def target_user(message: Message):
    # если команда ответом на сообщение, то смотрим того игрока
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user
    return message.from_user


@router.message(Command("stats"))
async def cmd_stats(message: Message, db: Database):
    user = target_user(message)
    char = db.approved_character(message.chat.id, user.id)
    if not char:
        await message.answer("Тут нет принятого персонажа.")
        return
    stats = db.get_stats(char["id"])
    lines = [f"{html.escape(s['name'])}: {s['value']}" for s in stats] or ["пока пусто"]
    await message.answer(f"<b>{html.escape(char['name'])}</b>\n" + "\n".join(lines), parse_mode="HTML")


@router.message(Command("setstat"))
async def cmd_setstat(message: Message, command: CommandObject, bot: Bot, db: Database):
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Только для админов.")
        return
    parts = (command.args or "").rsplit(maxsplit=1)
    if len(parts) != 2 or not parts[1].lstrip("-").isdigit():
        await message.answer("Ответь на сообщение игрока: /setstat Сила 12")
        return
    char = db.approved_character(message.chat.id, target_user(message).id)
    if not char:
        await message.answer("Тут нет принятого персонажа.")
        return
    name, value = parts[0][:30], int(parts[1])
    db.set_stat(char["id"], name, value)
    await message.answer(f"{html.escape(char['name'])}: {html.escape(name)} = {value}", parse_mode="HTML")


def parse_item(args: str | None):
    # "Зелье лечения 3" -> ("Зелье лечения", 3), без числа - одна штука
    parts = (args or "").strip().rsplit(maxsplit=1)
    if not parts:
        return None, 0
    if len(parts) == 2 and parts[1].isdigit():
        return parts[0][:50], int(parts[1])
    return " ".join(parts)[:50], 1


@router.message(Command("inv"))
async def cmd_inv(message: Message, db: Database):
    char = db.approved_character(message.chat.id, target_user(message).id)
    if not char:
        await message.answer("Тут нет принятого персонажа.")
        return
    items = db.get_inventory(char["id"])
    lines = [f"{html.escape(i['item'])} x{i['qty']}" for i in items] or ["пусто"]
    await message.answer(f"🎒 <b>{html.escape(char['name'])}</b>\n" + "\n".join(lines), parse_mode="HTML")


@router.message(Command("give", "take"))
async def cmd_give_take(message: Message, command: CommandObject, bot: Bot, db: Database):
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Только для админов.")
        return
    item, qty = parse_item(command.args)
    if not item or qty < 1:
        await message.answer(f"Ответь на сообщение игрока: /{command.command} Зелье 2")
        return
    char = db.approved_character(message.chat.id, target_user(message).id)
    if not char:
        await message.answer("Тут нет принятого персонажа.")
        return
    name = html.escape(char["name"])
    if command.command == "give":
        db.add_item(char["id"], item, qty)
        await message.answer(f"{name} получает: {html.escape(item)} x{qty}", parse_mode="HTML")
    elif db.remove_item(char["id"], item, qty):
        await message.answer(f"У {name} забрали: {html.escape(item)} x{qty}", parse_mode="HTML")
    else:
        await message.answer(f"У {name} нет столько: {html.escape(item)}", parse_mode="HTML")
