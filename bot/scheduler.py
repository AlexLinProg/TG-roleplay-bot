import asyncio
import html
import logging
from datetime import datetime, timezone

from aiogram import Bot

from .db import Database

log = logging.getLogger(__name__)

CHECK_EVERY = 30


async def send_due_events(bot: Bot, db: Database, now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    sent = 0
    for event in db.due_events(now.strftime("%Y-%m-%d %H:%M:%S")):
        # помечаем сразу, чтобы при ошибке не слать одно и то же каждые 30 секунд
        db.mark_event_done(event["id"])
        try:
            await bot.send_message(event["chat_id"], f"📜 <b>Событие</b>\n\n{html.escape(event['text'])}",
                                   parse_mode="HTML")
            sent += 1
        except Exception:
            log.exception("не смог отправить событие %s", event["id"])
    return sent


async def run_scheduler(bot: Bot, db: Database):
    while True:
        try:
            await send_due_events(bot, db)
        except Exception:
            log.exception("ошибка в планировщике")
        await asyncio.sleep(CHECK_EVERY)
