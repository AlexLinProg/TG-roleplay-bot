import html

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..dice import DiceError, roll

router = Router()


@router.message(Command("roll", "r"))
async def cmd_roll(message: Message, command: CommandObject):
    expr = command.args or "d20"
    try:
        result = roll(expr)
    except DiceError as e:
        await message.answer(f"{e}\nПример: /roll 2d6+3")
        return
    who = html.escape(message.from_user.first_name) if message.from_user else "Кто-то"
    text = f"🎲 {who}: {result.expr} = <b>{result.total}</b>"
    if len(result.parts) > 1 or "," in result.parts[0]:
        text += f"\n{' '.join(result.parts)}"
    await message.answer(text, parse_mode="HTML")
