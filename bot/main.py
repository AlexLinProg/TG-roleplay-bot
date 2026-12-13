import asyncio
import logging

from aiogram import Bot, Dispatcher

from .config import load_config
from .db import Database
from .handlers import setup_routers
from .middlewares import ActivityMiddleware
from .narrator import Narrator, StubNarrator
from .scheduler import run_scheduler


def create_dispatcher(db: Database, narrator: Narrator | None = None) -> Dispatcher:
    # db и narrator попадают в хендлеры аргументами
    dp = Dispatcher(db=db, narrator=narrator or StubNarrator())
    dp.message.outer_middleware(ActivityMiddleware())
    dp.include_router(setup_routers())
    return dp


async def main():
    logging.basicConfig(level=logging.INFO)
    config = load_config()
    db = Database(config.db_path)
    bot = Bot(config.token)
    dp = create_dispatcher(db)
    scheduler = asyncio.create_task(run_scheduler(bot, db))
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.cancel()
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
