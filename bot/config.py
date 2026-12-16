import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

# настройки берутся из .env рядом с ботом (пример в .env.example) или из окружения
load_dotenv()

# в этом поясе админ пишет время событий и в нём же бот их показывает
TZ = ZoneInfo(os.getenv("TIMEZONE", "Europe/Moscow"))


@dataclass
class Config:
    token: str
    db_path: str = "roleplay.db"


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN", "")
    if not token:
        raise SystemExit("нет BOT_TOKEN, заполни .env (пример в .env.example)")
    return Config(token=token, db_path=os.getenv("DB_PATH", "roleplay.db"))
