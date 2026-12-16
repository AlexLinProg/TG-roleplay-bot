from conftest import CHAT_ID, PLAYER


async def test_counts_only_plain_messages(chat):
    await chat.approved_character()
    await chat.send("Арвен натягивает тетиву", PLAYER)
    await chat.send("и ждёт", PLAYER)
    await chat.send("/roll", PLAYER)
    row = chat.db.get_activity(CHAT_ID, PLAYER)
    # ответы на анкету и команды не считаются
    assert row["messages"] == 2
    assert row["symbols"] == len("Арвен натягивает тетиву") + len("и ждёт")


async def test_top(chat):
    await chat.approved_character()
    await chat.send("привет", PLAYER)
    texts = await chat.send("/top")
    assert "🥇 Арвен" in texts[0]


async def test_top_empty(chat):
    texts = await chat.send("/top")
    assert texts == ["Пока никто не отписывался."]
