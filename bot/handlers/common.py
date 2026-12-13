from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

router = Router()

HELP = (
    "Я помогаю вести ролевой чат.\n\n"
    "/anketa - заполнить анкету персонажа\n"
    "/me - мой персонаж\n"
    "/pending - анкеты на проверке (админы)\n"
    "/stats - характеристики (ответом - чужие)\n"
    "/setstat Сила 12 - задать стат ответом на игрока (админы)\n"
    "/inv - инвентарь\n"
    "/give Зелье 2, /take Зелье - выдать и забрать предмет (админы)\n"
    "/locations, /go Таверна, /where - локации и кто где\n"
    "/addlocation Таверна - описание (админы)\n"
    "/time - время в мире\n"
    "/advance 2, /settime 3 вечер - двигать время (админы)\n"
    "/event 25.12 18:30 текст, /events, /delevent 3 - сюжетные события (админы)\n"
    "/top - самые активные персонажи, /activity - моя активность\n"
    "/warn причина, /unwarn, /mute 30, /unmute - модерация ответом на сообщение (админы)\n"
    "/warns - предупреждения\n"
    "/narrate подсказка - слово рассказчику (админы, пока заготовка)\n"
    "/roll 2d6+3 - бросить кубики (без аргумента d20)\n"
    "/help - эта справка"
)


@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я бот-помощник для ролевого чата.\n"
        "Добавь меня в группу и дай права админа. Все команды - /help"
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(HELP)
