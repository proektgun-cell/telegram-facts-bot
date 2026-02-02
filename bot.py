import asyncio
import logging
import random
import os
import json
from datetime import datetime
from aiogram import Bot, Dispatcher, Router
from aiogram.types import Message
from aiogram.filters import Command
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz
from dotenv import load_dotenv

# Загружаем настройки из .env файла
load_dotenv()

# Получаем настройки
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
TIMEZONE = "Europe/Moscow"

# Проверка настроек
if BOT_TOKEN == "ВАШ_ТОКЕН_ЗДЕСЬ" or BOT_TOKEN is None or "ВАШ_ТОКЕН" in str(BOT_TOKEN):
    raise ValueError("❌ ОШИБКА: Замените 'ВАШ_ТОКЕН_ЗДЕСЬ' в файле .env на реальный токен от @BotFather!")

if CHAT_ID == "ВАШ_CHAT_ID" or CHAT_ID is None or "ВАШ_CHAT" in str(CHAT_ID):
    raise ValueError("❌ ОШИБКА: Замените 'ВАШ_CHAT_ID' в файле .env на ваш реальный Chat ID!")

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# База фактов (30 фактов для быстрого старта)
FACTS_DATABASE = [
    {"category": "история", "text": "Фиолетовый цвет в Древнем Египте символизировал богатство. Краситель получали из редких морских моллюсков — для 1 грамма требовалось 10 000 улиток!", "photo": "https://images.unsplash.com/photo-1604908178988-4836c2c4a9a1?w=400&h=300&fit=crop"},
    {"category": "история", "text": "В Древнем Риме соль была настолько ценной, что солдатам платили жалование солью (лат. salarium). Отсюда пошло слово «зарплата».", "photo": "https://images.unsplash.com/photo-1587132137056-bfbf0166836e?w=400&h=300&fit=crop"},
    {"category": "история", "text": "Первый в мире банкомат появился в Лондоне в 1967 году. Его изобрёл актёр и изобретатель Джон Шеперд-Баррон.", "photo": "https://images.unsplash.com/photo-1560436224-29f5a5c3e34a?w=400&h=300&fit=crop"},
    
    {"category": "биология", "text": "Человеческий мозг генерирует около 70 000 мыслей в день и потребляет 20% всей энергии организма, хотя весит всего 2% от массы тела.", "photo": "https://images.unsplash.com/photo-1518291143625-0c3e8f5b5c3a?w=400&h=300&fit=crop"},
    {"category": "биология", "text": "ДНК человека на 50% совпадает с ДНК банана, на 90% — с кошкой, и на 98% — с шимпанзе. Это доказывает общее происхождение всех живых существ.", "photo": "https://images.unsplash.com/photo-1542600176-397e6b62c5b4?w=400&h=300&fit=crop"},
    {"category": "биология", "text": "Человеческое сердце делает около 100 000 ударов в день и перекачивает 7500 литров крови.", "photo": "https://images.unsplash.com/photo-1584982711105-6c197f4a7142?w=400&h=300&fit=crop"},
    
    {"category": "животные", "text": "Осьминоги обладают тремя сердцами: два для жабр и одно для тела. При плавании тело сердце останавливается.", "photo": "https://images.unsplash.com/photo-1585279491419-3a7e96f06164?w=400&h=300&fit=crop"},
    {"category": "животные", "text": "Кошки спят в среднем 15 часов в сутки. Во время сна они видят сны — можно заметить, как подёргиваются их усы и лапы.", "photo": "https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?w=400&h=300&fit=crop"},
    {"category": "животные", "text": "Слоны — единственные животные, которые не могут прыгать. Их ноги устроены так, что все кости направлены вниз.", "photo": "https://images.unsplash.com/photo-1543349427-2a8f2f5a8c65?w=400&h=300&fit=crop"},
    
    {"category": "психология", "text": "Человек принимает около 35 000 решений в день, большинство из которых принимаются подсознательно.", "photo": "https://images.unsplash.com/photo-1518291143625-0c3e8f5b5c3a?w=400&h=300&fit=crop"},
    {"category": "психология", "text": "Эффект Даннинга-Крюгера: люди с низкой компетентностью переоценивают свои способности, а эксперты — недооценивают.", "photo": "https://images.unsplash.com/photo-1518291143625-0c3e8f5b5c3a?w=400&h=300&fit=crop"},
    {"category": "психология", "text": "Люди запоминают негативные события лучше, чем позитивные — это эволюционный механизм выживания.", "photo": "https://images.unsplash.com/photo-1518291143625-0c3e8f5b5c3a?w=400&h=300&fit=crop"},
    
    {"category": "наука", "text": "Вселенная расширяется с ускорением. Через 100 миллиардов лет другие галактики станут невидимыми.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    {"category": "наука", "text": "Свет от Солнца достигает Земли за 8 минут 20 секунд, но фотонам требуется 100 000 лет, чтобы выбраться из ядра Солнца.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    {"category": "наука", "text": "Атомы на 99.9999999% состоят из пустого пространства. Если бы ядро атома было размером с горошину, электроны вращались бы на расстоянии 1 км.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    
    {"category": "география", "text": "Россия — самая большая страна в мире, занимающая 11% суши Земли. Её площадь — 17.1 миллиона кв.км.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    {"category": "география", "text": "Самое глубокое озеро в мире — Байкал, его глубина 1642 метра, содержит 20% мировых запасов пресной воды.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    {"category": "география", "text": "Сахара — крупнейшая пустыня в мире, площадью 9.2 миллиона кв.км. Температура днём достигает +58 градусов.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    
    {"category": "медицина", "text": "Человеческий мозг потребляет 20% всей энергии организма, хотя весит всего 2% от массы тела.", "photo": "https://images.unsplash.com/photo-1518291143625-0c3e8f5b5c3a?w=400&h=300&fit=crop"},
    {"category": "медицина", "text": "Сердце человека перекачивает около 7500 литров крови в день. За всю жизнь — около 250 миллионов литров.", "photo": "https://images.unsplash.com/photo-1584982711105-6c197f4a7142?w=400&h=300&fit=crop"},
    {"category": "медицина", "text": "В человеческом теле живёт больше бактерий, чем собственных клеток — соотношение 10:1. Большинство в кишечнике.", "photo": "https://images.unsplash.com/photo-1576085693701-777ad6bb1e8b?w=400&h=300&fit=crop"},
    
    {"category": "еда", "text": "Мёд никогда не портится — археологи находили съедобный мёд в древнеегипетских гробницах возрастом более 3000 лет!", "photo": "https://images.unsplash.com/photo-1509440159596-0249088772ff?w=400&h=300&fit=crop"},
    {"category": "еда", "text": "Шоколад токсичен для собак из-за теобромина, который они не могут метаболизировать.", "photo": "https://images.unsplash.com/photo-1549007994-cb92caebd54b?w=400&h=300&fit=crop"},
    {"category": "еда", "text": "Бананы радиоактивны из-за высокого содержания калия-40, но это безопасно для человека.", "photo": "https://images.unsplash.com/photo-1542600176-397e6b62c5b4?w=400&h=300&fit=crop"},
    
    {"category": "искусство", "text": "Мона Лиза Леонардо да Винчи никогда не продавалась — её купил король Франции Франциск I за 4000 экю.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    {"category": "искусство", "text": "Винсент Ван Гог продал только одну картину при жизни — «Красные виноградники» за 400 франков.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    {"category": "искусство", "text": "Бетховен начал терять слух в 26 лет, но продолжал сочинять музыку, включая 9-ю симфонию.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    
    {"category": "спорт", "text": "Олимпийские игры в Древней Греции проводились каждые 4 года в честь бога Зевса с 776 года до н.э.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    {"category": "спорт", "text": "Баскетбольное кольцо находится на высоте 3.05 метра от пола с 1891 года — эту высоту выбрал Джеймс Нейсмит.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    {"category": "спорт", "text": "Хоккейная шайба замораживается перед игрой, чтобы не подпрыгивала на льду.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    
    {"category": "космос", "text": "Солнце содержит 99.86% всей массы Солнечной системы и состоит на 73% из водорода.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    {"category": "космос", "text": "На Луне нет атмосферы, поэтому небо всегда чёрное, даже днём. Температура колеблется от +127 до -173 градусов.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"},
    {"category": "космос", "text": "Юпитер — самая большая планета в Солнечной системе, его масса в 318 раз больше Земли.", "photo": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=300&fit=crop"}
]

# Перемешиваем факты
random.shuffle(FACTS_DATABASE)

# Инициализация бота
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

# Файл состояния
STATE_FILE = "bot_state.json"
last_category = None

# Загрузка состояния
def load_state():
    global last_category
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                state = json.load(f)
                last_category = state.get('last_category')
                logger.info(f"Загружено состояние: последняя категория = {last_category}")
        except Exception as e:
            logger.warning(f"Не удалось загрузить состояние: {e}")

# Сохранение состояния
def save_state(category):
    try:
        state = {
            'last_category': category,
            'last_update': datetime.now().isoformat()
        }
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        logger.info(f"Сохранено состояние: категория = {category}")
    except Exception as e:
        logger.warning(f"Не удалось сохранить состояние: {e}")

# Получение случайного факта из другой категории
def get_random_fact(avoid_category=None):
    available_facts = [
        fact for fact in FACTS_DATABASE 
        if fact['category'] != avoid_category or avoid_category is None
    ]
    
    if not available_facts:
        available_facts = FACTS_DATABASE
    
    return random.choice(available_facts)

# Отправка факта
async def send_fact(target_chat_id=None):
    global last_category
    
    try:
        fact = get_random_fact(last_category)
        
        # Эмодзи для категорий
        category_emojis = {
            "история": "🏛️", "биология": "🧬", "животные": "🐾",
            "психология": "🧠", "наука": "🔬", "география": "🗺️",
            "медицина": "💊", "еда": "🍽️", "искусство": "🎨",
            "спорт": "⚽", "космос": "🚀"
        }
        
        emoji = category_emojis.get(fact['category'], "📚")
        caption = f"{emoji} {fact['category'].capitalize()}\n\n{fact['text']}"
        
        chat_to_send = target_chat_id if target_chat_id else CHAT_ID
        
        # Отправляем фото
        await bot.send_photo(
            chat_id=chat_to_send,
            photo=fact['photo'],
            caption=caption
        )
        
        # Сохраняем категорию
        last_category = fact['category']
        save_state(last_category)
        
        logger.info(f"✅ Отправлен факт из категории '{fact['category']}'")
        
    except Exception as e:
        logger.error(f"❌ Ошибка при отправке: {e}")
        
        # Если фото не загрузилось, отправляем текстом
        try:
            fact = get_random_fact(last_category)
            emoji = category_emojis.get(fact['category'], "📚")
            caption = f"{emoji} {fact['category'].capitalize()}\n\n{fact['text']}"
            
            chat_to_send = target_chat_id if target_chat_id else CHAT_ID
            await bot.send_message(chat_id=chat_to_send, text=caption)
            
            last_category = fact['category']
            save_state(last_category)
            
            logger.info(f"✅ Отправлен текстовый факт из категории '{fact['category']}'")
        except Exception as e2:
            logger.error(f"❌ Ошибка при отправке текста: {e2}")

# Обработчик команды /start
@router.message(Command("start"))
async def cmd_start(message: Message):
    response = (
        "👋 Привет! Я бот с удивительными фактами о мире!\n\n"
        "📚 Мои темы:\n"
        "• 🏛️ История и археология\n"
        "• 🧬 Биология и человеческое тело\n"
        "• 🐾 Животные и природа\n"
        "• 🧠 Психология и поведение\n"
        "• 🔬 Наука и технологии\n"
        "• 🗺️ География и путешествия\n"
        "• 💊 Медицина и здоровье\n"
        "• 🍽️ Еда и кулинария\n"
        "• 🎨 Искусство и культура\n"
        "• ⚽ Спорт и рекорды\n"
        "• 🚀 Космос и астрономия\n\n"
        "✨ Каждый день в 12:00 и 18:00 по Московскому времени я присылаю интересные факты с картинками.\n"
        "🎲 Факты никогда не повторяются подряд из одной темы!\n"
        "💬 Напиши /fact, чтобы получить случайный факт прямо сейчас!\n"
        "📊 Напиши /stats, чтобы узнать статистику."
    )
    await message.answer(response)

# Обработчик команды /fact
@router.message(Command("fact"))
async def cmd_fact(message: Message):
    await send_fact(message.chat.id)

# Обработчик команды /stats
@router.message(Command("stats"))
async def cmd_stats(message: Message):
    total_facts = len(FACTS_DATABASE)
    categories = set(f['category'] for f in FACTS_DATABASE)
    total_categories = len(categories)
    
    # Подсчёт фактов по категориям
    category_counts = {}
    for fact in FACTS_DATABASE:
        category_counts[fact['category']] = category_counts.get(fact['category'], 0) + 1
    
    stats = f"📊 Статистика бота:\n\n"
    stats += f"Всего фактов: {total_facts}\n"
    stats += f"Категорий: {total_categories}\n\n"
    stats += f"Фактов по категориям:\n"
    
    category_emojis = {
        "история": "🏛️", "биология": "🧬", "животные": "🐾",
        "психология": "🧠", "наука": "🔬", "география": "🗺️",
        "медицина": "💊", "еда": "🍽️", "искусство": "🎨",
        "спорт": "⚽", "космос": "🚀"
    }
    
    for category in sorted(category_counts.keys()):
        emoji = category_emojis.get(category, "📚")
        stats += f"{emoji} {category.capitalize()}: {category_counts[category]}\n"
    
    await message.answer(stats)

# Основная функция
async def main():
    # Загружаем состояние
    load_state()
    
    # Создаём планировщик
    scheduler = AsyncIOScheduler(timezone=pytz.timezone(TIMEZONE))
    
    # Добавляем задачи для отправки в 12:00 и 18:00
    scheduler.add_job(
        send_fact,
        CronTrigger(hour=12, minute=0, timezone=pytz.timezone(TIMEZONE)),
        id='daily_fact_12',
        replace_existing=True
    )
    
    scheduler.add_job(
        send_fact,
        CronTrigger(hour=18, minute=0, timezone=pytz.timezone(TIMEZONE)),
        id='daily_fact_18',
        replace_existing=True
    )
    
    # Запускаем планировщик
    scheduler.start()
    
    # Информация о боте
    total_facts = len(FACTS_DATABASE)
    total_categories = len(set(f['category'] for f in FACTS_DATABASE))
    
    print("=" * 60)
    print("✅ БОТ УСПЕШНО ЗАПУЩЕН!")
    print("=" * 60)
    print(f"📊 Всего фактов: {total_facts}")
    print(f"📚 Категорий: {total_categories}")
    print(f"⏰ Отправка: 12:00 и 18:00 по Московскому времени")
    print(f"🎲 Защита от повторов: ВКЛЮЧЕНА")
    print("=" * 60)
    print("💬 Напишите боту /start чтобы начать общение!")
    print("=" * 60)
    print("⚠️  Не закрывайте это окно — пока оно открыто, бот работает!")
    print("=" * 60)
    
    # Запускаем бота
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())