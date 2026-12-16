from datetime import datetime, timezone

from bot.handlers.events import TZ, parse_when
from bot.scheduler import send_due_events
from conftest import CHAT_ID, PLAYER


def test_parse_when_same_year():
    now = datetime(2026, 12, 3, 12, 0, tzinfo=TZ)
    assert parse_when("25.12", "18:30", now) == datetime(2026, 12, 25, 18, 30, tzinfo=TZ)


def test_parse_when_next_year():
    now = datetime(2026, 12, 3, 12, 0, tzinfo=TZ)
    assert parse_when("05.01", "10:00", now).year == 2027


async def test_event_command(chat):
    texts = await chat.send("/event 01.01 12:00 Над городом взошла красная луна")
    assert "запланировано" in texts[0]
    events = chat.db.upcoming_events(CHAT_ID)
    assert len(events) == 1
    # в базе время по UTC, обратно должно получиться 01.01 12:00 в поясе бота
    run_at = datetime.strptime(events[0]["run_at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    assert f"{run_at.astimezone(TZ):%d.%m %H:%M}" == "01.01 12:00"


async def test_player_cannot_add_event(chat):
    await chat.send("/event 01.01 12:00 спойлер", PLAYER)
    assert chat.db.upcoming_events(CHAT_ID) == []


async def test_delevent(chat):
    event_id = chat.db.add_event(CHAT_ID, "2099-01-01 00:00:00", "потом")
    await chat.send(f"/delevent #{event_id}")
    assert chat.db.upcoming_events(CHAT_ID) == []


async def test_scheduler_sends_due_events(chat):
    chat.db.add_event(CHAT_ID, "2026-12-01 10:00:00", "Пошёл <снег>")
    chat.db.add_event(CHAT_ID, "2099-01-01 00:00:00", "ещё рано")
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)
    assert await send_due_events(chat.bot, chat.db, now) == 1
    assert await send_due_events(chat.bot, chat.db, now) == 0
    texts = chat.texts()
    assert len(texts) == 1 and "&lt;снег&gt;" in texts[0]
    assert len(chat.db.upcoming_events(CHAT_ID)) == 1
