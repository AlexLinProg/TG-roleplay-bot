"""Фейковый бот: запросы к телеге не уходят, а складываются в список.

Юзер 1 считается владельцем чата (админ), остальные обычные участники.
"""
from datetime import datetime
from itertools import count

import pytest
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import GetChatMember, SendMessage
from aiogram.types import CallbackQuery, Chat, ChatMemberMember, ChatMemberOwner, Message, Update, User

from bot.db import Database
from bot.main import create_dispatcher

CHAT_ID = -100
ADMIN = 1
PLAYER = 2


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls = []

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        if isinstance(method, SendMessage):
            return Message(
                message_id=len(self.calls),
                date=datetime.now(),
                chat=Chat(id=method.chat_id, type="supergroup"),
                text=method.text,
            )
        if isinstance(method, GetChatMember):
            user = User(id=method.user_id, is_bot=False, first_name="u")
            if method.user_id == ADMIN:
                return ChatMemberOwner(user=user, is_anonymous=False)
            return ChatMemberMember(user=user)
        return True

    async def close(self):
        pass

    async def stream_content(self, *args, **kwargs):
        yield b""


def make_user(user_id: int) -> User:
    names = {ADMIN: "Админ", PLAYER: "Игрок"}
    return User(id=user_id, is_bot=False, first_name=names.get(user_id, f"user{user_id}"))


class FakeChat:
    """Шлёт апдейты в диспетчер и отдаёт то, что ответил бот."""

    def __init__(self):
        self.session = FakeSession()
        self.bot = Bot("42:TEST", session=self.session)
        self.db = Database(":memory:")
        self.dp = create_dispatcher(self.db)
        self.ids = count(1)

    def _message(self, text: str, user_id: int, reply_to: int | None = None) -> Message:
        reply = None
        if reply_to is not None:
            reply = Message(
                message_id=next(self.ids),
                date=datetime.now(),
                chat=Chat(id=CHAT_ID, type="supergroup"),
                from_user=make_user(reply_to),
                text="...",
            )
        return Message(
            message_id=next(self.ids),
            date=datetime.now(),
            chat=Chat(id=CHAT_ID, type="supergroup"),
            from_user=make_user(user_id),
            text=text,
            reply_to_message=reply,
        )

    async def send(self, text: str, user_id: int = ADMIN, reply_to: int | None = None) -> list[str]:
        start = len(self.session.calls)
        update = Update(update_id=next(self.ids), message=self._message(text, user_id, reply_to))
        await self.dp.feed_update(self.bot, update)
        return self.texts(start)

    async def click(self, data: str, user_id: int = ADMIN):
        start = len(self.session.calls)
        query = CallbackQuery(
            id=str(next(self.ids)),
            chat_instance="test",
            from_user=make_user(user_id),
            data=data,
            message=Message(
                message_id=next(self.ids), date=datetime.now(), chat=Chat(id=CHAT_ID, type="supergroup"), text="..."
            ),
        )
        await self.dp.feed_update(self.bot, Update(update_id=next(self.ids), callback_query=query))
        return self.session.calls[start:]

    def texts(self, start: int = 0) -> list[str]:
        return [c.text for c in self.session.calls[start:] if getattr(c, "text", None)]

    def methods(self) -> list[str]:
        return [type(c).__name__ for c in self.session.calls]

    async def approved_character(self, user_id: int = PLAYER, name: str = "Арвен"):
        await self.send("/anketa", user_id)
        await self.send(name, user_id)
        await self.send("эльфийка, лучница", user_id)
        await self.send("тихая, из северного леса", user_id)
        char = self.db.get_character(CHAT_ID, user_id)
        await self.click(f"char:approve:{char['id']}")
        return self.db.get_character(CHAT_ID, user_id)


@pytest.fixture
def chat():
    c = FakeChat()
    yield c
    c.db.close()
    # роутеры живут в модулях, а aiogram даёт подключить роутер только к одному родителю,
    # так что после теста отцепляем их, иначе следующий диспетчер не соберётся
    def detach(router):
        for sub in router.sub_routers:
            detach(sub)
            sub._parent_router = None
        router.sub_routers.clear()
    detach(c.dp)
