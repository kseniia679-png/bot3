


import asyncio
import html
import os
import random
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ChatAction
from aiogram.filters import Command, CommandStart

# Для публичного GitHub держим пустым, а при локальном запуске можно задать
# переменную окружения BOT_TOKEN или временно вписать токен в кавычки.
TOKEN = os.getenv("BOT_TOKEN", "").strip()

# Сюда при локальном тесте можно вписать свой ID числом (например, 5073121501)
# или задать переменную окружения ALLOWED_CHAT_ID. На GitHub лучше оставить None.
_env_chat_id = os.getenv("ALLOWED_CHAT_ID", "").strip()
ALLOWED_CHAT_ID: int | None = (
    int(_env_chat_id) if _env_chat_id.lstrip("-").isdigit() else None
)

if not TOKEN:
    raise RuntimeError(
        "Токен не задан. Укажи BOT_TOKEN в переменных окружения "
        "или впиши токен в TOKEN перед локальным запуском."
    )

bot = Bot(token=TOKEN)
dp = Dispatcher()

chat_modes: dict[int, str] = {}
used_replies: dict[int, set[str]] = {}
tasks_by_chat: dict[int, list[str]] = {}
focus_tasks: dict[int, asyncio.Task] = {}

GREETINGS = [
    "Привет! Я на связи — какие планы или просто поболтаем?",
    "Хей, рада видеть! Как проходит день, что сейчас в фокусе?",
    "Привет-привет! Я тут, не скучаю. С чего начнём?",
    "Здорово, что заглянула! Как настроение и дела?",
    "На месте! Рассказывай, как дела — разберём задачи или покрутим идеи?"
]

WHAT_DOING_REPLIES = [
    "Болтаю с тобой и держу руку на пульсе. А ты чем сейчас занята?",
    "Сижу в сети, жду твоих мыслей и задач. Что делаешь?",
    "Ничего сверхсложного — готова подхватить любую тему или помочь с делами. Как у тебя движется?"
]

PROGRESS_REPLIES = [
    "О, класс! Люблю, когда дело сдвигается с места. Что именно получилось?",
    "Круто! Как ощущения — стало понятнее или ещё нужно докрутить?",
    "Звучит бодро! Пойдём дальше по списку или сделаешь короткую паузу?"
]

TIRED_REPLIES = [
    "Похоже, пора немного выдохнуть. Сильно устала или просто накопилось за день?",
    "Когда голова уже кипит, иногда лучший шаг — отложить дела на 10 минут и попить воды.",
    "Если сил почти ноль — давай без напряга. Могу помочь разбить дело на мелкие шаги или просто отвлечь.",
    "Понимаю... Не обязательно тащить всё за один присест. Что сейчас можно отложить?"
]

CODE_STUDY_REPLIES = [
    "Учёба и код — отличная тема. На каком этапе сейчас или что собираешь?",
    "Звучит знакомо! Можем накидать шаги через /plan или закинуть задачу в /task.",
    "Люблю, когда дело движется. Это рутина или какая-то интересная задачка?",
    "Если задача кажется большой — рассказывай, разобьём на пару простых шагов."
]

FOOD_REPLIES = [
    "Про еду я всегда за! Ты уже поела или только прикидываешь, что перекусить?",
    "Звучит аппетитно. На голодный желудок думать сложнее — может, сначала пауза на еду?",
    "Хорошая идея не забывать про еду. Что-то вкусное на примете или просто перекус?"
]

SHORT_ACK_REPLIES = [
    "Принято! Если что — я рядом.",
    "Договорились. Буду на связи.",
    "Хорошо, пиши, как будет удобно."
]

QUESTIONS = [
    "Хороший вопрос — смотря с какой стороны посмотреть. А ты сама к чему склоняешься?",
    "Хм, звучит интересно. Расскажешь поподробнее, что именно зацепило?",
    "Не всё так однозначно, но идея любопытная. Какой вариант тебе самой ближе?",
    "Интересный поворот. А как ты бы решила это прямо сейчас, без лишних усложнений?"
]

CALM_REPLIES = [
    "Поняла тебя. Хочешь разобрать это по шагам или просто обсудить?",
    "Приняла. Если нужно разложить мысли по полочкам — я рядом.",
    "Спокойно и ясно. Что дальше по плану?",
    "Услышала. Продолжим эту тему или переключимся на что-то другое?"
]

LIVELY_REPLIES = [
    "Звучит бодро! И что дальше по плану?",
    "Люблю такие повороты! Расскажешь подробнее, с чего всё началось?",
    "Выглядит интересно — а как тебе самой такой вариант?",
    "Классная тема! Хочешь, накидаю план действий или просто пообсуждаем?",
    "А если взглянуть под другим углом — что скажешь?"
]


def is_allowed(message: types.Message) -> bool:
    if ALLOWED_CHAT_ID is None:
        return True
    return message.chat.id == ALLOWED_CHAT_ID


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
        await asyncio.sleep(random.uniform(0.6, 1.3))
    except Exception as e:
        print("Ошибка typing:", e)
    await message.answer(text)


@dp.message(CommandStart())
async def start(message: types.Message):
    if not is_allowed(message):
        return
    chat_id = message.chat.id
    chat_modes.setdefault(chat_id, "lively")
    await human_reply(
        message,
        "Привет! Я снова на связи — могу и просто поболтать, и помочь с делами.\n\n"
        "Команды:\n"
        "/task текст — добавить задачу\n"
        "/list — показать список задач\n"
        "/done номер — закрыть задачу\n"
        "/plan тема — накидать шаги\n"
        "/focus [минуты] — таймер фокуса (по умолчанию 25 мин)\n"
        "/mode — сменить стиль (поживее / поспокойнее)\n"
        "/ping — проверить связь"
    )


@dp.message(Command("mode"))
async def switch_mode(message: types.Message):
    if not is_allowed(message):
        return
    chat_id = message.chat.id
    current = chat_modes.get(chat_id, "lively")
    new_mode = "calm" if current == "lively" else "lively"
    chat_modes[chat_id] = new_mode
    text = (
        "Переключилась на стиль поспокойнее — без лишней суеты."
        if new_mode == "calm"
        else "Переключилась на стиль поживее — поехали бодрее!"
    )
    await human_reply(message, text)


@dp.message(Command("ping"))
async def ping(message: types.Message):
    if not is_allowed(message):
        return
    await human_reply(message, "На месте, не сплю! Связь живая, я готова.")


@dp.message(Command("task"))
async def add_task(message: types.Message):
    if not is_allowed(message):
        return
    chat_id = message.chat.id
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await human_reply(message, "Напиши так: /task доделать практику")
        return

    task_text = parts[1].strip()
    tasks = tasks_by_chat.setdefault(chat_id, [])
    tasks.append(task_text)
    await human_reply(message, f"Записала #{len(tasks)}: «{html.escape(task_text)}». Сделаем!")


@dp.message(Command("list"))
async def show_tasks(message: types.Message):
    if not is_allowed(message):
        return
    chat_id = message.chat.id
    tasks = tasks_by_chat.get(chat_id, [])
    if not tasks:
        await human_reply(message, "Список задач пока пуст. Добавь что-нибудь через /task.")
        return

    lines = [f"{idx}. {html.escape(item)}" for idx, item in enumerate(tasks, start=1)]
    await human_reply(message, "Твои задачи:\n" + "\n".join(lines))


@dp.message(Command("done"))
async def complete_task(message: types.Message):
    if not is_allowed(message):
        return
    chat_id = message.chat.id
    parts = (message.text or "").split(maxsplit=1)
    tasks = tasks_by_chat.get(chat_id, [])
    if not tasks:
        await human_reply(message, "Задач в списке сейчас нет.")
        return

    if len(parts) < 2 or not parts[1].strip().isdigit():
        await human_reply(message, "Укажи номер задачи, например: /done 1")
        return

    index = int(parts[1].strip()) - 1
    if index < 0 or index >= len(tasks):
        await human_reply(message, f"Задачи с номером {index + 1} нет. Глянь список через /list.")
        return

    removed = tasks.pop(index)
    await human_reply(message, f"Отлично, вычеркнула: «{html.escape(removed)}». Осталось: {len(tasks)}.")


@dp.message(Command("plan"))
async def make_plan(message: types.Message):
    if not is_allowed(message):
        return
    chat_id = message.chat.id
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await human_reply(message, "Напиши тему, например: /plan сделать бота")
        return

    topic = html.escape(parts[1].strip())
    plan_text = (
        f"Накидала быстрый план для «{topic}»:\n"
        "1. Чётко сформулировать результат (за 3–5 минут).\n"
        "2. Выбрать самый простой первый шаг и сделать без идеала.\n"
        "3. Проверить, что всё работает, и убрать лишнее.\n"
        "4. Сделать короткую паузу и закрепить итог."
    )
    await human_reply(message, plan_text)


async def _focus_timer(chat_id: int, minutes: int) -> None:
    try:
        await asyncio.sleep(minutes * 60)
        await bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
        await asyncio.sleep(0.7)
        await bot.send_message(
            chat_id=chat_id,
            text=f"Время фокус-сессии ({minutes} мин) вышло! Как продвинулась — делаем перерыв?"
        )
    except asyncio.CancelledError:
        pass


@dp.message(Command("focus"))
async def start_focus(message: types.Message):
    if not is_allowed(message):
        return
    chat_id = message.chat.id
    parts = (message.text or "").split(maxsplit=1)
    minutes = 25
    if len(parts) > 1 and parts[1].strip().isdigit():
        minutes = max(1, min(180, int(parts[1].strip())))

    old_task = focus_tasks.get(chat_id)
    if old_task and not old_task.done():
        old_task.cancel()

    focus_tasks[chat_id] = asyncio.create_task(_focus_timer(chat_id, minutes))
    await human_reply(message, f"Запустила фокус на {minutes} мин. Погнали без лишних отвлечений!")


@dp.message()
async def chat(message: types.Message):
    if not is_allowed(message):
        return
    chat_id = message.chat.id

    if not message.text:
        await human_reply(message, "Напиши словами, что имеешь в виду — так проще поболтать и помочь.")
        return

    raw_text = message.text.strip()
    lower = raw_text.lower()
    mode = chat_modes.get(chat_id, "lively")

    if any(word in lower for word in ("привет", "ку", "здарова", "хай", "доброе")):
        reply = pick_unique(chat_id, GREETINGS)
    elif any(phrase in lower for phrase in ("что делаешь", "чем занята", "как дела")):
        reply = pick_unique(chat_id, WHAT_DOING_REPLIES)
    elif any(word in lower for word in ("сделала", "готово", "получилось", "дописала", "закончила")):
        reply = pick_unique(chat_id, PROGRESS_REPLIES)
    elif any(word in lower for word in ("устал", "устала", "сил нет", "вымотал", "сонн", "спать")):
        reply = pick_unique(chat_id, TIRED_REPLIES)
    elif any(word in lower for word in ("учёб", "учеба", "код", "задач", "пар", "проект", "работ", "апи", "api")):
        reply = pick_unique(chat_id, CODE_STUDY_REPLIES)
    elif any(word in lower for word in ("ед", "есть", "поесть", "обед", "ужин", "завтрак", "рамен", "кофе", "чай")):
        reply = pick_unique(chat_id, FOOD_REPLIES)
    elif lower in ("хорошо", "ок", "окей", "ладно", "угу", "ага", "понятно", "ясно", "норм"):
        reply = pick_unique(chat_id, SHORT_ACK_REPLIES)
    elif "?" in raw_text:
        reply = pick_unique(chat_id, QUESTIONS)
    elif mode == "calm":
        reply = pick_unique(chat_id, CALM_REPLIES)
    else:
        reply = pick_unique(chat_id, LIVELY_REPLIES)

    await human_reply(message, reply)


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())





