import html
from datetime import datetime, timedelta, timezone

from aiogram import Bot, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import ChatPermissions, Message, User

from ..db import Database
from ..utils import is_admin

router = Router()

MAX_WARNS = 3
AUTOMUTE_MINUTES = 60
MUTE_MAX = 7 * 24 * 60  # неделя в минутах


def mention(user: User) -> str:
    return html.escape(user.full_name)


async def get_target(message: Message, bot: Bot) -> User | None:
    """Проверки для команд модерации. Возвращает того, кому ответили, или None (ответ уже отправлен)."""
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Это могут только админы.")
        return None
    reply = message.reply_to_message
    if not reply or not reply.from_user:
        await message.answer("Ответь этой командой на сообщение игрока.")
        return None
    user = reply.from_user
    if user.is_bot or await is_admin(bot, message.chat.id, user.id):
        await message.answer("Админов и ботов так нельзя.")
        return None
    return user


async def mute(bot: Bot, chat_id: int, user_id: int, minutes: int):
    until = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    await bot.restrict_chat_member(
        chat_id, user_id, ChatPermissions(can_send_messages=False), until_date=until
    )


@router.message(Command("warn"))
async def cmd_warn(message: Message, command: CommandObject, bot: Bot, db: Database):
    user = await get_target(message, bot)
    if not user:
        return
    reason = (command.args or "").strip()[:200]
    count = db.add_warn(message.chat.id, user.id, reason)
    text = f"⚠️ {mention(user)} получает предупреждение ({count}/{MAX_WARNS})"
    if reason:
        text += f"\nПричина: {html.escape(reason)}"
    if count >= MAX_WARNS:
        await mute(bot, message.chat.id, user.id, AUTOMUTE_MINUTES)
        db.clear_warns(message.chat.id, user.id)
        text += f"\n\n🔇 Набралось {MAX_WARNS}, мут на {AUTOMUTE_MINUTES} мин. Предупреждения обнулены."
    await message.answer(text, parse_mode="HTML")


@router.message(Command("unwarn"))
async def cmd_unwarn(message: Message, bot: Bot, db: Database):
    user = await get_target(message, bot)
    if not user:
        return
    if not db.remove_last_warn(message.chat.id, user.id):
        await message.answer("Предупреждений и так нет.")
        return
    count = db.count_warns(message.chat.id, user.id)
    await message.answer(f"Снял одно предупреждение с {mention(user)}, осталось {count}", parse_mode="HTML")


@router.message(Command("warns"))
async def cmd_warns(message: Message, db: Database):
    reply = message.reply_to_message
    user = reply.from_user if reply and reply.from_user else message.from_user
    warns = db.get_warns(message.chat.id, user.id)
    if not warns:
        await message.answer(f"У {mention(user)} предупреждений нет", parse_mode="HTML")
        return
    lines = [f"{i}. {html.escape(w['reason']) or 'без причины'}" for i, w in enumerate(warns, 1)]
    await message.answer(
        f"Предупреждения {mention(user)} ({len(warns)}/{MAX_WARNS}):\n" + "\n".join(lines), parse_mode="HTML"
    )


@router.message(Command("mute"))
async def cmd_mute(message: Message, command: CommandObject, bot: Bot):
    user = await get_target(message, bot)
    if not user:
        return
    arg = (command.args or "").strip()
    if arg and not arg.isdigit():
        await message.answer("Пример: /mute 30 (в минутах)")
        return
    minutes = int(arg) if arg else AUTOMUTE_MINUTES
    if not 1 <= minutes <= MUTE_MAX:
        await message.answer(f"Минут от 1 до {MUTE_MAX}.")
        return
    await mute(bot, message.chat.id, user.id, minutes)
    await message.answer(f"🔇 {mention(user)} молчит {minutes} мин.", parse_mode="HTML")


@router.message(Command("unmute"))
async def cmd_unmute(message: Message, bot: Bot):
    user = await get_target(message, bot)
    if not user:
        return
    await bot.restrict_chat_member(
        message.chat.id,
        user.id,
        ChatPermissions(
            can_send_messages=True,
            can_send_audios=True,
            can_send_documents=True,
            can_send_photos=True,
            can_send_videos=True,
            can_send_video_notes=True,
            can_send_voice_notes=True,
            can_send_polls=True,
            can_send_other_messages=True,
            can_add_web_page_previews=True,
        ),
    )
    await message.answer(f"🔊 {mention(user)} снова может писать", parse_mode="HTML")
