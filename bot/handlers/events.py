import html
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from aiogram import Bot, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..db import Database
from ..utils import is_admin

router = Router()

TZ = ZoneInfo("Europe/Moscow")


def parse_when(date_part: str, time_part: str, now: datetime) -> datetime | None:
    # "25.12 18:30" в часовом поясе чата, год текущий
    try:
        dt = datetime.strptime(f"{date_part} {time_part} {now.year}", "%d.%m %H:%M %Y")
    except ValueError:
        return None
    dt = dt.replace(tzinfo=now.tzinfo)
    if dt < now - timedelta(days=1):
        # дата уже была в этом году, значит имели в виду следующий
        dt = dt.replace(year=now.year + 1)
    return dt


@router.message(Command("event"))
async def cmd_event(message: Message, command: CommandObject, bot: Bot, db: Database):
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Только для админов.")
        return
    parts = (command.args or "").split(maxsplit=2)
    usage = "Формат: /event 25.12 18:30 На город опускается туман..."
    if len(parts) < 3:
        await message.answer(usage)
        return
    now = datetime.now(TZ)
    when = parse_when(parts[0], parts[1], now)
    if not when:
        await message.answer(usage)
        return
    if when <= now:
        await message.answer("Это время уже прошло.")
        return
    run_at = when.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    event_id = db.add_event(message.chat.id, run_at, parts[2][:2000])
    await message.answer(f"Событие #{event_id} запланировано на {when:%d.%m %H:%M}")


def local_time(run_at: str) -> str:
    dt = datetime.strptime(run_at, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    return f"{dt.astimezone(TZ):%d.%m %H:%M}"


@router.message(Command("events"))
async def cmd_events(message: Message, bot: Bot, db: Database):
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        # тексты событий - сюрприз для игроков, поэтому только админам
        await message.answer("Только для админов.")
        return
    events = db.upcoming_events(message.chat.id)
    if not events:
        await message.answer("Запланированных событий нет.")
        return
    lines = [f"#{e['id']} {local_time(e['run_at'])} - {html.escape(e['text'][:80])}" for e in events]
    await message.answer("📜 Скоро:\n" + "\n".join(lines), parse_mode="HTML")


@router.message(Command("delevent"))
async def cmd_delevent(message: Message, command: CommandObject, bot: Bot, db: Database):
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Только для админов.")
        return
    arg = (command.args or "").strip().lstrip("#")
    if not arg.isdigit():
        await message.answer("Формат: /delevent 3")
        return
    if db.delete_event(message.chat.id, int(arg)):
        await message.answer(f"Событие #{arg} удалено.")
    else:
        await message.answer("Такого события нет.")
