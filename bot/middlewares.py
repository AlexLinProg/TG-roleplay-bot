from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message

from .utils import is_group


class ActivityMiddleware(BaseMiddleware):
    """Считает обычные сообщения в группе, команды не считаются."""

    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        text = event.text or event.caption or ""
        counts = (
            is_group(event.chat.type)
            and event.from_user
            and not event.from_user.is_bot
            and not text.startswith("/")
            and data.get("raw_state") is None  # ответы на анкету не считаем
        )
        if counts:
            data["db"].track_message(event.chat.id, event.from_user.id, len(text))
        return await handler(event, data)
