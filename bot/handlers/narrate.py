import html

from aiogram import Bot, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..db import Database
from ..narrator import Narrator, Scene
from ..utils import is_admin
from .world import world_time_text

router = Router()


@router.message(Command("narrate"))
async def cmd_narrate(message: Message, command: CommandObject, bot: Bot, db: Database, narrator: Narrator):
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Рассказчика зовут админы.")
        return
    day, part = db.get_world(message.chat.id)
    # сцену берём от локации персонажа админа, если он есть
    char = db.approved_character(message.chat.id, message.from_user.id)
    location = char["location"] if char else None
    characters = [
        row["name"]
        for row in db.characters_by_location(message.chat.id)
        if location and row["location"] == location
    ]
    scene = Scene(
        world_time=world_time_text(day, part),
        location=location,
        characters=characters,
        hint=(command.args or "").strip()[:300],
    )
    text = await narrator.narrate(scene)
    await message.answer("📖 " + html.escape(text), parse_mode="HTML")
