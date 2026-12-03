from aiogram import Router

from . import common


def setup_routers() -> Router:
    root = Router()
    root.include_router(common.router)
    return root
