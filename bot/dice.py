import random
import re
from dataclasses import dataclass, field

MAX_DICE = 100
MAX_SIDES = 1000

# кусок выражения: +2d6, -1, d20
TERM = re.compile(r"([+-]?)(\d*)d(\d+)|([+-]?)(\d+)")


class DiceError(ValueError):
    pass


@dataclass
class Roll:
    expr: str
    total: int = 0
    parts: list[str] = field(default_factory=list)


def roll(expr: str, rng: random.Random | None = None) -> Roll:
    rng = rng or random
    text = expr.replace(" ", "").lower() or "d20"
    pos = 0
    result = Roll(expr=text)
    while pos < len(text):
        m = TERM.match(text, pos)
        if not m or m.end() == pos:
            raise DiceError(f"не понял выражение: {expr}")
        if pos > 0 and text[pos] not in "+-":
            raise DiceError(f"не понял выражение: {expr}")
        if m.group(3) is not None:
            sign = -1 if m.group(1) == "-" else 1
            count = int(m.group(2) or 1)
            sides = int(m.group(3))
            if count < 1 or count > MAX_DICE:
                raise DiceError(f"кубиков можно от 1 до {MAX_DICE}")
            if sides < 2 or sides > MAX_SIDES:
                raise DiceError(f"граней можно от 2 до {MAX_SIDES}")
            values = [rng.randint(1, sides) for _ in range(count)]
            result.total += sign * sum(values)
            result.parts.append(f"{m.group(1)}{count}d{sides}[{', '.join(map(str, values))}]")
        else:
            sign = -1 if m.group(4) == "-" else 1
            value = int(m.group(5))
            result.total += sign * value
            result.parts.append(f"{m.group(4)}{value}")
        pos = m.end()
    return result
