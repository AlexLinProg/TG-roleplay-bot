import html

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from ..db import Database

router = Router()

MEDALS = ["🥇", "🥈", "🥉"]


@router.message(Command("top"))
async def cmd_top(message: Message, db: Database):
    rows = db.top_characters(message.chat.id)
    if not rows:
        await message.answer("Пока никто не отписывался.")
        return
    lines = []
    for i, row in enumerate(rows):
        place = MEDALS[i] if i < len(MEDALS) else f"{i + 1}."
        lines.append(f"{place} {html.escape(row['name'])} - {row['messages']} сообщ., {row['symbols']} симв.")
    await message.answer("📊 Самые активные:\n" + "\n".join(lines), parse_mode="HTML")


@router.message(Command("activity"))
async def cmd_activity(message: Message, db: Database):
    row = db.get_activity(message.chat.id, message.from_user.id)
    if not row:
        await message.answer("Ты тут ещё ничего не писал(а).")
        return
    await message.answer(f"Сообщений: {row['messages']}\nСимволов: {row['symbols']}")
