import random

import pytest

from bot.dice import DiceError, roll


def test_default_is_d20():
    for _ in range(50):
        assert 1 <= roll("").total <= 20


def test_modifier():
    r = roll("2d6+3", random.Random(1))
    assert 5 <= r.total <= 15
    assert r.parts[-1] == "+3"


def test_minus_and_spaces():
    r = roll("1d4 - 10")
    assert -9 <= r.total <= -6


@pytest.mark.parametrize("expr", ["abc", "d1", "0d6", "1000d6", "d100000", "2d6*3"])
def test_bad_expressions(expr):
    with pytest.raises(DiceError):
        roll(expr)


async def test_roll_command(chat):
    texts = await chat.send("/roll 2d6+3")
    assert texts and texts[0].startswith("🎲 Админ: 2d6+3 = <b>")


async def test_roll_bad_command(chat):
    texts = await chat.send("/roll кот")
    assert "Пример" in texts[0]
