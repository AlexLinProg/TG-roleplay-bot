import asyncio
import logging

from aiogram import Bot, Dispatcher

from .config import load_config
from .db import Database
from .handlers import setup_routers


def create_dispatcher(db: Database) -> Dispatcher:
    # db попадает в хендлеры аргументом db
    dp = Dispatcher(db=db)
    dp.include_router(setup_routers())
    return dp


async def main():
    logging.basicConfig(level=logging.INFO)
    config = load_config()
    db = Database(config.db_path)
    bot = Bot(config.token)
    dp = create_dispatcher(db)
    try:
        await dp.start_polling(bot)
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
