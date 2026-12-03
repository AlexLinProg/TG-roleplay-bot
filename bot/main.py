import asyncio
import logging

from aiogram import Bot, Dispatcher

from .config import load_config
from .handlers import setup_routers


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    dp.include_router(setup_routers())
    return dp


async def main():
    logging.basicConfig(level=logging.INFO)
    config = load_config()
    bot = Bot(config.token)
    dp = create_dispatcher()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
