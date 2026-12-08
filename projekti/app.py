


import asyncio
import html
import random
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ChatAction
from aiogram.filters import Command, CommandStart

# Вставь сюда токен из @BotFather в кавычки
TOKEN = "9011938598:AAH7S8s-dTo2WRDx4gLDijpAhv1ywEmv_QU"

# Твой chat_id из Telegram
CHAT_ID = 5073121501

# Через сколько секунд бот напишет сам (для теста стоит 20 сек; потом можно поставить 1800 или 3600)
IDLE_SECONDS = 20
CHECK_EVERY = 5

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Простое состояние стиля общения для чата
chat_modes: dict[int, str] = {}
last_activity: dict[int, float] = {}
used_replies: dict[int, set[str]] = {}

GREETINGS = [
    "Привет! Я на связи, о чём поболтаем?",
    "Хей, радa видеть! Как проходит день?",
    "Привет-привет! Что нового?"
]

QUESTIONS = [
    "Хороший вопрос — смотря с какой стороны посмотреть. А ты как думаешь?",
    "Хм, звучит интересно. Расскажешь поподробнее?",
    "Не всё так однозначно, но идея любопытная. Зачем спрашиваешь?"
]

CALM_REPLIES = [
    "Понялa тебя. Звучит спокойно и по делу: «{text}».",
    "Принято. Если нужно что-то обсудить или разложить по полочкам — я рядом."
]

LIVELY_REPLIES = [
    "О, «{text}» — звучит бодро! Давай раскрутим эту тему.",
    "Люблю такие повороты! И что дальше по плану?",
    "Записалa в голову: «{text}». Выглядит интересно!"
]

PROACTIVE_MESSAGES = [
    "Эй, я тут! Как проходят дела?",
    "Давно молчишь — решила сделать паузу или ушла в задачи?",
    "Подкину тему: о чём сейчас думаешь или чем занята?"
]


def mark_activity(chat_id: int) -> None:
    last_activity[chat_id] = asyncio.get_running_loop().time()


def pick_unique(chat_id: int, candidates: list[str]) -> str:
    seen = used_replies.setdefault(chat_id, set())
    available = [item for item in candidates if item not in seen]
    if not available:
        for item in candidates:
            seen.discard(item)
        available = candidates
    chosen = random.choice(available)
    seen.add(chosen)
    return chosen


async def human_reply(message: types.Message, text: str) -> None:
    """Показывает статус 'печатает...' и делает короткую паузу перед ответом."""
    try:
        await bot.send_chat_action(chat_id=message.chat.id, action=ChatAction.TYPING)
        await asyncio.sleep(random.uniform(0.6, 1.4))
    except Exception as e:
        print("Ошибка typing:", e)
    await message.answer(text)


@dp.message(CommandStart())
async def start(message: types.Message):
    chat_id = message.chat.id
    mark_activity(chat_id)
    chat_modes.setdefault(chat_id, "lively")
    await human_reply(
        message,
        f"Привет! Я запустился и готовa болтать. Твой chat_id: {message.chat.id}\n\n"
        "Команды:\n"
        "/mode — переключить стиль (поживее / поспокойнее)\n"
        "/ping — проверить, не уснул ли я"
    )


@dp.message(Command("mode"))
async def switch_mode(message: types.Message):
    chat_id = message.chat.id
    mark_activity(chat_id)
    current = chat_modes.get(chat_id, "lively")
    new_mode = "calm" if current == "lively" else "lively"
    chat_modes[chat_id] = new_mode
    text = (
        "Переключился на стиль поспокойнее."
        if new_mode == "calm"
        else "Переключился на стиль поживее!"
    )
    await human_reply(message, text)


@dp.message(Command("ping"))
async def ping(message: types.Message):
    mark_activity(message.chat.id)
    await human_reply(message, "На месте, не сплю! Всё работает.")


@dp.message()
async def chat(message: types.Message):
    chat_id = message.chat.id
    mark_activity(chat_id)

    if not message.text:
        await human_reply(message, "Напиши словами, что имеешь в виду — так проще поболтать.")
        return

    raw_text = message.text.strip()
    safe_text = html.escape(raw_text)
    lower = raw_text.lower()
    mode = chat_modes.get(chat_id, "lively")

    if any(word in lower for word in ("привет", "ку", "здарова", "хай", "доброе")):
        reply = pick_unique(chat_id, GREETINGS)
    elif "?" in raw_text:
        reply = pick_unique(chat_id, QUESTIONS)
    elif mode == "calm":
        reply = pick_unique(chat_id, CALM_REPLIES).format(text=safe_text)
    else:
        reply = pick_unique(chat_id, LIVELY_REPLIES).format(text=safe_text)

    await human_reply(message, reply)


async def proactive_loop() -> None:
    loop = asyncio.get_running_loop()
    last_activity.setdefault(CHAT_ID, loop.time() - IDLE_SECONDS)

    while True:
        await asyncio.sleep(CHECK_EVERY)
        now = loop.time()
        prev = last_activity.get(CHAT_ID, now)
        if now - prev >= IDLE_SECONDS:
            last_activity[CHAT_ID] = now
            text = pick_unique(CHAT_ID, PROACTIVE_MESSAGES)
            try:
                await bot.send_chat_action(chat_id=CHAT_ID, action=ChatAction.TYPING)
                await asyncio.sleep(random.uniform(0.6, 1.2))
                await bot.send_message(chat_id=CHAT_ID, text=text)
            except Exception as e:
                print("Ошибка автоотправки:", e)


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    asyncio.create_task(proactive_loop())
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

