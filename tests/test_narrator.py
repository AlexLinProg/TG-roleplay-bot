from bot.narrator import Narrator, Scene, StubNarrator
from conftest import PLAYER


async def test_stub():
    text = await StubNarrator().narrate(Scene(world_time="День 1, утро", location="Таверна", characters=["Арвен"]))
    assert "Таверна" in text and "Арвен" in text


async def test_narrate_only_admin(chat):
    texts = await chat.send("/narrate", PLAYER)
    assert texts == ["Рассказчика зовут админы."]


async def test_custom_narrator(chat):
    class Echo(Narrator):
        async def narrate(self, scene):
            return f"эхо: {scene.hint}"

    chat.dp["narrator"] = Echo()
    texts = await chat.send("/narrate гроза")
    assert texts == ["📖 эхо: гроза"]
