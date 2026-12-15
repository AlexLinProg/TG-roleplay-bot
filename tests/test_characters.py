from aiogram.methods import AnswerCallbackQuery

from conftest import CHAT_ID, PLAYER


async def test_anketa_goes_to_review(chat):
    await chat.send("/anketa", PLAYER)
    await chat.send("Арвен", PLAYER)
    await chat.send("эльфийка", PLAYER)
    texts = await chat.send("лучница", PLAYER)
    assert "Новая анкета" in texts[0]
    assert chat.db.get_character(CHAT_ID, PLAYER)["status"] == "pending"


async def test_only_admin_can_approve(chat):
    await chat.send("/anketa", PLAYER)
    await chat.send("Арвен", PLAYER)
    await chat.send("эльфийка", PLAYER)
    await chat.send("лучница", PLAYER)
    char = chat.db.get_character(CHAT_ID, PLAYER)
    calls = await chat.click(f"char:approve:{char['id']}", PLAYER)
    answer = [c for c in calls if isinstance(c, AnswerCallbackQuery)][0]
    assert answer.show_alert
    assert chat.db.get_character(CHAT_ID, PLAYER)["status"] == "pending"


async def test_approve(chat):
    char = await chat.approved_character()
    assert char["status"] == "approved"
    texts = await chat.send("/me", PLAYER)
    assert "Арвен" in texts[0]


async def test_commands_work_during_anketa(chat):
    await chat.send("/anketa", PLAYER)
    texts = await chat.send("/roll", PLAYER)
    assert texts[0].startswith("🎲")
