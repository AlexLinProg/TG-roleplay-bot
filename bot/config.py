import os
from dataclasses import dataclass


@dataclass
class Config:
    token: str
    db_path: str = "roleplay.db"


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN", "")
    if not token:
        raise SystemExit("нет BOT_TOKEN в окружении")
    return Config(token=token)
