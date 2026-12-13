from aiogram import Router

from . import activity, characters, common, dice, events, moderation, narrate, sheet, world


def setup_routers() -> Router:
    root = Router()
    root.include_router(common.router)
    root.include_router(characters.router)
    root.include_router(dice.router)
    root.include_router(sheet.router)
    root.include_router(world.router)
    root.include_router(events.router)
    root.include_router(activity.router)
    root.include_router(moderation.router)
    root.include_router(narrate.router)
    return root
