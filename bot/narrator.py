"""Рассказчик. Пока только интерфейс и заглушка, модель не подключена.

Чтобы подключить своего рассказчика, наследуйся от Narrator, реализуй narrate()
и передай объект в create_dispatcher(db, narrator=...).
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Scene:
    """Всё, что рассказчик знает о текущем моменте в чате."""

    world_time: str
    location: str | None = None
    characters: list[str] = field(default_factory=list)
    hint: str = ""


class Narrator(ABC):
    @abstractmethod
    async def narrate(self, scene: Scene) -> str:
        """Вернуть текст от лица рассказчика."""


class StubNarrator(Narrator):
    """Заглушка: собирает текст из того, что есть в сцене."""

    async def narrate(self, scene: Scene) -> str:
        lines = [scene.world_time]
        if scene.location:
            lines.append(f"Место: {scene.location}")
        if scene.characters:
            lines.append("Рядом: " + ", ".join(scene.characters))
        if scene.hint:
            lines.append(f"Подсказка ведущего: {scene.hint}")
        lines.append("")
        lines.append("(рассказчик пока не подключён, тут будет описание сцены)")
        return "\n".join(lines)
