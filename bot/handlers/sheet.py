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
