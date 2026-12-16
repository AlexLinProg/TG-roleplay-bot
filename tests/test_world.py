from bot.handlers.world import shift
from conftest import CHAT_ID, PLAYER


def test_shift():
    assert shift(1, 0, 1) == (1, 1)
    assert shift(1, 3, 1) == (2, 0)
    assert shift(2, 2, 7) == (4, 1)


async def test_locations_and_go(chat):
    await chat.approved_character()
    await chat.send("/addlocation Таверна - шумно и пахнет элем")
    texts = await chat.send("/go таверна", PLAYER)
    assert "Таверна" in texts[0]
    assert chat.db.get_character(CHAT_ID, PLAYER)["location"] == "Таверна"
    texts = await chat.send("/where")
    assert "Арвен" in texts[0]


async def test_go_unknown_location(chat):
    await chat.approved_character()
    await chat.send("/go Луна", PLAYER)
    assert chat.db.get_character(CHAT_ID, PLAYER)["location"] is None


async def test_time(chat):
    await chat.send("/advance 5")
    assert chat.db.get_world(CHAT_ID) == (2, 1)
    await chat.send("/settime 3 вечер")
    assert chat.db.get_world(CHAT_ID) == (3, 2)
    texts = await chat.send("/time", PLAYER)
    assert "День 3, вечер" in texts[0]


async def test_player_cannot_move_time(chat):
    await chat.send("/advance 5", PLAYER)
    assert chat.db.get_world(CHAT_ID) == (1, 0)
