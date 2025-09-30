from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from keyboards.inline import get_main_menu_keyboard
from database.connection import get_user

router = Router()

@router.message(CommandStart())
async def start_handler(message: Message):
    """Обработчик команды /start"""
    
    # Создаем или получаем пользователя
    user = await get_user(message.from_user.id)
    
    welcome_text = f"""
🎵 <b>Добро пожаловать в AI Music Creator Bot!</b>

Привет, {message.from_user.full_name}! 👋

Я помогу тебе создать уникальную музыку с твоим голосом!

<b>Что я умею:</b>
🎤 Клонировать твой голос
🎵 Создавать песни в любом стиле
✍️ Писать тексты песен с правильными ударениями
🎬 Генерировать видеоклипы
🎨 Объединять всё в готовый музыкальный продукт

<b>Выбери действие из меню ниже:</b>
"""
    
    await message.answer(
        welcome_text,
        parse_mode="HTML",
        reply_markup=get_main_menu_keyboard()
    )

@router.message(Command("help"))
async def help_handler(message: Message):
    """Обработчик команды /help"""
    
    help_text = """
📚 <b>Помощь по использованию бота</b>

<b>🎤 Клонирование голоса:</b>
- Запишите голосовое сообщение 10-30 секунд
- Говорите четко и эмоционально
- Лучше записать 2-3 образца для качества

<b>✍️ Ударения в тексте:</b>
- слово(а) - ударение на букву 'а'
- слово[2] - ударение на 2-й слог
- Пример: молоко(о) → молок+о

<b>🎵 Создание песни:</b>
1. Клонируйте голос
2. Напишите или сгенерируйте текст
3. Выберите стиль музыки
4. Дождитесь обработки (2-3 минуты)

<b>🎬 Создание клипа:</b>
- Опишите визуальный стиль
- Выберите тип видео
- Можно добавить субтитры

<b>❓ Частые вопросы:</b>

<i>Q: Сколько времени занимает создание песни?</i>
A: Обычно 2-3 минуты

<i>Q: Можно ли изменить готовую песню?</i>
A: Да, можно перегенерировать с другими параметрами

<i>Q: Какие форматы поддерживаются?</i>
A: MP3 для аудио, MP4 для видео

<b>Команды:</b>
/start - Главное меню
/help - Эта справка
/my_songs - Мои песни
/settings - Настройки

<b>Поддержка:</b> @your_support_bot
"""
    
    await message.answer(help_text, parse_mode="HTML")

@router.message(Command("my_songs"))
async def my_songs_handler(message: Message):
    """Показать песни пользователя"""
    
    from database.connection import get_session
    from database.models import Song
    from sqlalchemy import select
    
    async with get_session() as session:
        result = await session.execute(
            select(Song).where(Song.user_id == message.from_user.id).order_by(Song.created_at.desc())
        )
        songs = result.scalars().all()
    
    if not songs:
        await message.answer("У вас пока нет созданных песен. Давайте создадим первую! 🎵")
        return
    
    songs_list = "🎵 <b>Ваши песни:</b>\n\n"
    for i, song in enumerate(songs[:10], 1):
        songs_list += f"{i}. {song.title or 'Без названия'} - {song.style}\n"
        songs_list += f"   📅 {song.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
    
    await message.answer(songs_list, parse_mode="HTML")