


import asyncio
import random
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ChatAction
from aiogram.filters import Command, CommandStart

# Вставь сюда свой свежий токен из @BotFather прямо в кавычки
TOKEN = "9011938598:AAH7S8s-dTo2WRDx4gLDijpAhv1ywEmv_QU"

# Твой chat_id из Telegram
CHAT_ID = 5073121501

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Простое состояние стиля общения для чата
chat_modes: dict[int, str] = {}

GREETINGS = [
    "Привет! Я на связи, о чём поболтаем?",
    "Хей, рад видеть! Как проходит день?",
    "Привет-привет! Что нового?"
]

QUESTIONS = [
    "Хороший вопрос — смотря с какой стороны посмотреть. А ты как думаешь?",
    "Хм, звучит интересно. Расскажешь поподробнее?",
    "Не всё так однозначно, но идея любопытная. Зачем спрашиваешь?"
]

CALM_REPLIES = [
    "Понял тебя. Звучит спокойно и по делу: «{text}».",
    "Принято. Если нужно что-то обсудить или разложить по полочкам — я рядом."
]

LIVELY_REPLIES = [
    "О, «{text}» — звучит бодро! Давай раскрутим эту тему.",
    "Люблю такие повороты! И что дальше по плану?",
    "Записал в голову: «{text}». Выглядит интересно!"
]


async def human_reply(message: types.Message, text: str) -> None:
    """Показывает статус 'печатает...' и делает короткую паузу перед ответом."""
    await bot.send_chat_action(chat_id=message.chat.id, action=ChatAction.TYPING)
    await asyncio.sleep(random.uniform(0.6, 1.4))
    await message.answer(text)


@dp.message(CommandStart())
async def start(message: types.Message):
    chat_modes.setdefault(message.chat.id, "lively")
    await human_reply(
        message,
        f"Привет! Я запустился и готов болтать. Твой chat_id: {message.chat.id}\n\n"
        "Команды:\n"
        "/mode — переключить стиль (поживее / поспокойнее)\n"
        "/ping — проверить, не уснул ли я"
    )


@dp.message(Command("mode"))
async def switch_mode(message: types.Message):
    current = chat_modes.get(message.chat.id, "lively")
    new_mode = "calm" if current == "lively" else "lively"
    chat_modes[message.chat.id] = new_mode

    label = "поспокойнее" if new_mode == "calm" else "поживее"
    await human_reply(message, f"Окей, переключился на режим «{label}».")


@dp.message(Command("ping"))
async def ping(message: types.Message):
    await human_reply(message, "На месте, не сплю! Связь отличная.")


@dp.message()
async def talk(message: types.Message):
    if not message.text:
        await human_reply(message, "Я пока лучше понимаю текст — напиши словами, что имел в виду.")
        return

    text = message.text.strip()
    lower = text.lower()
    mode = chat_modes.get(message.chat.id, "lively")

    if any(word in lower for word in ("привет", "ку", "здарова", "хай", "доброе")):
        reply = random.choice(GREETINGS)
    elif "?" in text:
        reply = random.choice(QUESTIONS)
    elif mode == "calm":
        reply = random.choice(CALM_REPLIES).format(text=text)
    else:
        reply = random.choice(LIVELY_REPLIES).format(text=text)

    await human_reply(message, reply)


async def main():
    await bot.delete_webhook(drop_pending_updates=True)

    await bot.send_chat_action(chat_id=CHAT_ID, action=ChatAction.TYPING)
    await asyncio.sleep(0.8)
    await bot.send_message(
        chat_id=CHAT_ID,
        text="Я снова в сети. Напиши что-нибудь — пообщаемся!"
    )

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
