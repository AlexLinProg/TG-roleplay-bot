from aiogram import Router

from . import common, dice


def setup_routers() -> Router:
    root = Router()
    root.include_router(common.router)
    root.include_router(dice.router)
    return root
