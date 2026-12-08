from aiogram import Router

from . import characters, common, dice, sheet


def setup_routers() -> Router:
    root = Router()
    root.include_router(common.router)
    root.include_router(characters.router)
    root.include_router(dice.router)
    root.include_router(sheet.router)
    return root
