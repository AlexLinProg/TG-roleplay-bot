from conftest import PLAYER


async def test_setstat_and_stats(chat):
    char = await chat.approved_character()
    await chat.send("/setstat Сила 12", reply_to=PLAYER)
    await chat.send("/setstat Ловкость -1", reply_to=PLAYER)
    stats = {row["name"]: row["value"] for row in chat.db.get_stats(char["id"])}
    assert stats == {"Сила": 12, "Ловкость": -1}
    texts = await chat.send("/stats", PLAYER)
    assert "Сила" in texts[0] and "12" in texts[0]


async def test_player_cannot_setstat(chat):
    char = await chat.approved_character()
    await chat.send("/setstat Сила 99", PLAYER, reply_to=PLAYER)
    assert chat.db.get_stats(char["id"]) == []


async def test_give_and_take(chat):
    char = await chat.approved_character()
    await chat.send("/give Зелье 3", reply_to=PLAYER)
    await chat.send("/take Зелье 2", reply_to=PLAYER)
    assert [tuple(r) for r in chat.db.get_inventory(char["id"])] == [("Зелье", 1)]
    texts = await chat.send("/take Зелье 5", reply_to=PLAYER)
    assert "нет столько" in texts[0]
    await chat.send("/take Зелье", reply_to=PLAYER)
    assert chat.db.get_inventory(char["id"]) == []
