from conftest import ADMIN, CHAT_ID, PLAYER


async def test_player_cannot_warn(chat):
    texts = await chat.send("/warn", PLAYER, reply_to=ADMIN)
    assert texts == ["Это могут только админы."]


async def test_warn_and_unwarn(chat):
    texts = await chat.send("/warn флуд", reply_to=PLAYER)
    assert "(1/3)" in texts[0] and "флуд" in texts[0]
    await chat.send("/unwarn", reply_to=PLAYER)
    assert chat.db.count_warns(CHAT_ID, PLAYER) == 0


async def test_three_warns_mute(chat):
    for _ in range(3):
        texts = await chat.send("/warn", reply_to=PLAYER)
    assert "мут" in texts[0]
    assert "RestrictChatMember" in chat.methods()
    assert chat.db.count_warns(CHAT_ID, PLAYER) == 0


async def test_mute_validation(chat):
    texts = await chat.send("/mute abc", reply_to=PLAYER)
    assert "Пример" in texts[0]
    texts = await chat.send("/mute 0", reply_to=PLAYER)
    assert "от 1" in texts[0]
    assert "RestrictChatMember" not in chat.methods()


async def test_cannot_warn_admin(chat):
    texts = await chat.send("/warn", reply_to=ADMIN)
    assert "нельзя" in texts[0]
