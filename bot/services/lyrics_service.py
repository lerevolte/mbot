Вы правы! Давайте дополним недостающие файлы из архитектуры:
1. База данных (database/)
python# database/__init__.py
from .models import Base, User, VoiceProfile, Song, Video
from .connection import get_session, init_database

__all__ = ['Base', 'User', 'VoiceProfile', 'Song', 'Video', 'get_session', 'init_database']

# database/models.py
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, Boolean, ForeignKey, LargeBinary
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, index=True)
    username = Column(String(255))
    full_name = Column(String(255))
    language_code = Column(String(10), default='ru')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Отношения
    voice_profiles = relationship("VoiceProfile", back_populates="user", cascade="all, delete-orphan")
    songs = relationship("Song", back_populates="user", cascade="all, delete-orphan")
    videos = relationship("Video", back_populates="user", cascade="all, delete-orphan")

class VoiceProfile(Base):
    __tablename__ = 'voice_profiles'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    elevenlabs_voice_id = Column(String(255), unique=True)
    name = Column(String(255))
    description = Column(Text)
    sample_file_path = Column(String(500))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Отношения
    user = relationship("User", back_populates="voice_profiles")
    songs = relationship("Song", back_populates="voice_profile")

class Song(Base):
    __tablename__ = 'songs'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    voice_profile_id = Column(Integer, ForeignKey('voice_profiles.id'), nullable=True)
    
    title = Column(String(255))
    lyrics = Column(Text)
    lyrics_with_stress = Column(Text)  # Текст с ударениями
    style = Column(String(100))
    duration = Column(Float)
    
    # Пути к файлам
    instrumental_path = Column(String(500))
    vocals_path = Column(String(500))
    final_song_path = Column(String(500))
    
    # Метаданные
    tempo = Column(Integer)
    key_signature = Column(String(20))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Отношения
    user = relationship("User", back_populates="songs")
    voice_profile = relationship("VoiceProfile", back_populates="songs")
    videos = relationship("Video", back_populates="song")

class Video(Base):
    __tablename__ = 'videos'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    song_id = Column(Integer, ForeignKey('songs.id'), nullable=True)
    
    title = Column(String(255))
    description = Column(Text)
    prompt = Column(Text)
    style = Column(String(100))
    duration = Column(Float)
    
    video_path = Column(String(500))
    thumbnail_path = Column(String(500))
    
    has_subtitles = Column(Boolean, default=False)
    aspect_ratio = Column(String(20), default='16:9')
    resolution = Column(String(20), default='1920x1080')
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Отношения
    user = relationship("User", back_populates="videos")
    song = relationship("Song", back_populates="videos")

# database/connection.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from contextlib import asynccontextmanager
import logging

from config import settings
from .models import Base

logger = logging.getLogger(__name__)

# Создаем движок
engine = create_async_engine(
    settings.DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://'),
    echo=False,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# Создаем фабрику сессий
AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def init_database():
    """Инициализация базы данных"""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

@asynccontextmanager
async def get_session():
    """Контекстный менеджер для работы с сессией"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

async def get_user(telegram_id: int):
    """Получение или создание пользователя"""
    async with get_session() as session:
        from sqlalchemy import select
        
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            user = User(telegram_id=telegram_id)
            session.add(user)
            await session.commit()
        
        return user
2. Клавиатуры (keyboards/)
python# keyboards/__init__.py
from .inline import (
    get_main_menu_keyboard,
    get_song_options_keyboard,
    get_style_keyboard,
    get_video_options_keyboard,
    get_confirm_keyboard
)

__all__ = [
    'get_main_menu_keyboard',
    'get_song_options_keyboard', 
    'get_style_keyboard',
    'get_video_options_keyboard',
    'get_confirm_keyboard'
]

# keyboards/inline.py
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import Optional, List

def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎵 Создать песню", callback_data="create_song")],
        [InlineKeyboardButton(text="🎤 Клонировать голос", callback_data="clone_voice")],
        [InlineKeyboardButton(text="🎬 Создать клип", callback_data="create_video_only")],
        [InlineKeyboardButton(text="✍️ Написать текст песни", callback_data="write_lyrics")],
        [InlineKeyboardButton(text="📚 Мои работы", callback_data="my_works")],
        [InlineKeyboardButton(text="⚙️ Настройки", callback_data="settings")],
        [InlineKeyboardButton(text="ℹ️ Помощь", callback_data="help")]
    ])

def get_song_options_keyboard() -> InlineKeyboardMarkup:
    """Опции для песни"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Продолжить", callback_data="continue_song")],
        [InlineKeyboardButton(text="✏️ Изменить ударения", callback_data="edit_stress")],
        [InlineKeyboardButton(text="🔄 Ввести текст заново", callback_data="reenter_lyrics")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")]
    ])

def get_style_keyboard() -> InlineKeyboardMarkup:
    """Выбор стиля музыки"""
    styles = [
        ("🎸 Рок", "rock"),
        ("🎹 Поп", "pop"),
        ("🎤 Рэп/Хип-хоп", "rap"),
        ("🎺 Джаз", "jazz"),
        ("🎻 Классика", "classical"),
        ("🎧 Электронная", "electronic"),
        ("🎵 Народная", "folk"),
        ("💫 R&B", "rnb"),
        ("🌴 Регги", "reggae"),
        ("🤘 Металл", "metal"),
        ("🎭 Опера", "opera"),
        ("🪕 Кантри", "country")
    ]
    
    keyboard = []
    for i in range(0, len(styles), 2):
        row = []
        row.append(InlineKeyboardButton(text=styles[i][0], callback_data=f"style_{styles[i][1]}"))
        if i + 1 < len(styles):
            row.append(InlineKeyboardButton(text=styles[i+1][0], callback_data=f"style_{styles[i+1][1]}"))
        keyboard.append(row)
    
    keyboard.append([InlineKeyboardButton(text="🎨 Свой стиль", callback_data="style_custom")])
    keyboard.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_video_options_keyboard() -> InlineKeyboardMarkup:
    """Опции для видео"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Музыкальный клип", callback_data="video_music_video")],
        [InlineKeyboardButton(text="📝 Лирик-видео", callback_data="video_lyric_video")],
        [InlineKeyboardButton(text="🎨 Визуализация", callback_data="video_visualization")],
        [InlineKeyboardButton(text="🌈 Абстракция", callback_data="video_abstract")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back")]
    ])

def get_confirm_keyboard(action: str = "confirm") -> InlineKeyboardMarkup:
    """Клавиатура подтверждения"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да", callback_data=f"{action}_yes"),
            InlineKeyboardButton(text="❌ Нет", callback_data=f"{action}_no")
        ]
    ])

def get_voice_samples_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для образцов голоса"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить еще образец", callback_data="add_voice_sample")],
        [InlineKeyboardButton(text="✅ Достаточно, продолжить", callback_data="finish_voice_samples")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")]
    ])

def get_lyrics_help_keyboard() -> InlineKeyboardMarkup:
    """Помощь по написанию текстов"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💡 Генерировать с ИИ", callback_data="generate_lyrics_ai")],
        [InlineKeyboardButton(text="📝 Написать самому", callback_data="write_own_lyrics")],
        [InlineKeyboardButton(text="📚 Примеры", callback_data="lyrics_examples")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back")]
    ])
3. Хендлеры (handlers/)
python# handlers/__init__.py
from . import start, voice_cloning, song_creation, video_creation, common

__all__ = ['start', 'voice_cloning', 'song_creation', 'video_creation', 'common']

# handlers/start.py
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

# handlers/voice_cloning.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ContentType
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from typing import List
import io

from services.voice_service import VoiceService
from keyboards.inline import get_voice_samples_keyboard
from database.connection import get_session, get_user
from database.models import VoiceProfile
from utils.file_manager import FileManager

router = Router()

class VoiceCloning(StatesGroup):
    waiting_for_samples = State()
    processing = State()

voice_service = VoiceService()
file_manager = FileManager()

@router.callback_query(F.data == "clone_voice")
async def start_voice_cloning(callback: CallbackQuery, state: FSMContext):
    """Начало процесса клонирования голоса"""
    
    instruction_text = """
🎤 <b>Клонирование голоса</b>

Для создания качественного клона твоего голоса мне нужны образцы.

<b>Рекомендации для записи:</b>
- Длительность: 10-30 секунд
- Говорите четко и с выражением
- Избегайте фонового шума
- Можно читать любой текст или говорить свободно
- Лучше записать 2-3 образца

<b>Пример текста для чтения:</b>
<i>"Привет! Меня зовут [имя], и я записываю образец своего голоса. 
Сегодня прекрасный день, светит солнце, поют птицы. 
Я люблю музыку и хочу создать свою уникальную песню.
Это будет потрясающе!"</i>

Отправь первое голосовое сообщение:
"""
    
    await callback.message.edit_text(
        instruction_text,
        parse_mode="HTML"
    )
    
    await state.set_state(VoiceCloning.waiting_for_samples)
    await state.update_data(voice_samples=[])
    await callback.answer()

@router.message(VoiceCloning.waiting_for_samples, content_types=[ContentType.VOICE, ContentType.AUDIO])
async def process_voice_sample(message: Message, state: FSMContext):
    """Обработка голосового образца"""
    
    data = await state.get_data()
    samples = data.get('voice_samples', [])
    
    status_msg = await message.answer("⏳ Обрабатываю образец...")
    
    try:
        # Скачиваем файл
        if message.voice:
            file_id = message.voice.file_id
            duration = message.voice.duration
        else:
            file_id = message.audio.file_id
            duration = message.audio.duration
        
        # Проверяем длительность
        if duration < 5:
            await status_msg.edit_text("❌ Образец слишком короткий. Минимум 5 секунд.")
            return
        elif duration > 60:
            await status_msg.edit_text("❌ Образец слишком длинный. Максимум 60 секунд.")
            return
        
        # Скачиваем и сохраняем
        file = await message.bot.get_file(file_id)
        audio_data = io.BytesIO()
        await message.bot.download_file(file.file_path, audio_data)
        audio_data.seek(0)
        
        # Сохраняем образец
        samples.append(audio_data.getvalue())
        await state.update_data(voice_samples=samples)
        
        samples_count = len(samples)
        
        await status_msg.edit_text(
            f"✅ Образец #{samples_count} добавлен!\n\n"
            f"Качество записи: {'Отличное' if duration >= 10 else 'Хорошее'}\n"
            f"Длительность: {duration} сек.\n\n"
            f"{'Рекомендую добавить еще 1-2 образца для лучшего качества.' if samples_count < 3 else 'Достаточно образцов для качественного клона!'}",
            reply_markup=get_voice_samples_keyboard()
        )
        
    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка при обработке: {str(e)}")

@router.callback_query(F.data == "finish_voice_samples")
async def finish_voice_cloning(callback: CallbackQuery, state: FSMContext):
    """Завершение клонирования голоса"""
    
    data = await state.get_data()
    samples = data.get('voice_samples', [])
    
    if not samples:
        await callback.answer("Нужен хотя бы один образец!", show_alert=True)
        return
    
    status_msg = await callback.message.edit_text(
        "🔬 Начинаю клонирование голоса...\n\n"
        "⏳ Анализ спектра голоса...\n"
        "⏳ Обучение нейросети...\n"
        "⏳ Создание голосового профиля...\n\n"
        "Это займет около минуты."
    )
    
    try:
        # Конвертируем байты обратно в BytesIO
        audio_files = [io.BytesIO(sample) for sample in samples]
        
        # Клонируем голос
        user = await get_user(callback.from_user.id)
        voice_id = await voice_service.clone_voice(
            audio_files=audio_files,
            name=f"Voice_{user.telegram_id}",
            description=f"Клонированный голос пользователя {callback.from_user.full_name}"
        )
        
        # Сохраняем в БД
        async with get_session() as session:
            voice_profile = VoiceProfile(
                user_id=user.id,
                elevenlabs_voice_id=voice_id,
                name=f"Мой голос",
                description="Основной голосовой профиль"
            )
            session.add(voice_profile)
            await session.commit()
        
        await status_msg.edit_text(
            "✅ <b>Голос успешно клонирован!</b>\n\n"
            "Теперь ты можешь:\n"
            "• Создавать песни своим голосом\n"
            "• Озвучивать любые тексты\n"
            "• Экспериментировать со стилями\n\n"
            "Давай создадим первую песню? 🎵",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🎵 Создать песню", callback_data="create_song")],
                [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")]
            ])
        )
        
        await state.clear()
        
    except Exception as e:
        await status_msg.edit_text(
            f"❌ Ошибка при клонировании: {str(e)}\n\n"
            "Попробуйте записать образцы заново."
        )
        await state.clear()

# handlers/common.py
from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext

from keyboards.inline import get_main_menu_keyboard

router = Router()

@router.callback_query(F.data == "main_menu")
async def back_to_main_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    
    await callback.message.edit_text(
        "🎵 <b>Главное меню</b>\n\nВыберите действие:",
        parse_mode="HTML",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "cancel")
async def cancel_action(callback: CallbackQuery, state: FSMContext):
    """Отмена текущего действия"""
    await state.clear()
    
    await callback.message.edit_text(
        "❌ Действие отменено.\n\nВозвращаю в главное меню...",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "back")
async def back_action(callback: CallbackQuery, state: FSMContext):
    """Шаг назад"""
    # Логика возврата на предыдущий шаг
    current_state = await state.get_state()
    
    # Определяем куда вернуться based on current state
    await callback.message.edit_text(
        "⬅️ Возвращаю назад...",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()
4. Сервисы (services/)
python# services/__init__.py
from .voice_service import VoiceService
from .music_service import MusicService
from .video_service import VideoService
from .lyrics_service import LyricsService
from .audio_processor import AudioProcessor

__all__ = [
    'VoiceService',
    'MusicService', 
    'VideoService',
    'LyricsService',
    'AudioProcessor'
]

# services/lyrics_service.py
import openai
from typing import Dict, List, Optional
import re

from config import settings

class LyricsService:
    """Сервис для генерации и обработки текстов песен"""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
    
    async def generate_lyrics(
        self,
        theme: str,
        style: str = "pop",
        language: str = "russian",
        mood: str = "neutral",
        structure: Optional[str] = None
    ) -> Dict:
        """
        Генерация текста песни с помощью GPT-4
        
        Returns:
            Dict с текстом и метаданными
        """
        
        # Определяем структуру песни
        if not structure:
            structure = """
            - Куплет 1 (4 строки)
            - Припев (4 строки)
            - Куплет 2 (4 строки)
            - Припев (4 строки)
            - Бридж (2-4 строки)
            - Припев (4 строки)
            """
        
        prompt = f"""
        Напиши текст песни на {language} языке.
        
        Тема: {theme}
        Стиль: {style}
        Настроение: {mood}
        
        Структура песни:
        {structure}
        
        Требования:
        1. Текст должен быть эмоциональным и запоминающимся
        2. Используй рифмы и ритм, подходящие для стиля {style}
        3. Каждая часть должна быть четко обозначена (Куплет 1:, Припев:, и т.д.)
        4. Добавь эмоциональную глубину и метафоры
        5. Текст должен быть современным и актуальным
        
        После текста добавь:
        - Рекомендуемый темп (BPM)
        - Рекомендуемая тональность
        - Эмоциональные акценты для исполнения
        """
        
        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": "Ты профессиональный автор песен с опытом написания хитов. Ты умеешь создавать тексты, которые трогают сердца и запоминаются."
                },
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=1000
        )
        
        lyrics_text = response.choices[0].message.content
        
        # Парсим результат
        parsed = self._parse_lyrics(lyrics_text)
        
        return parsed
    
    def _parse_lyrics(self, text: str) -> Dict:
        """Парсинг сгенерированного текста"""
        
        lines = text.split('\n')
        
        lyrics_parts = {
            'verse1': [],
            'chorus': [],
            'verse2': [],
            'bridge': [],
            'full_text': '',
            'metadata': {}
        }
        
        current_part = None
        full_lyrics = []
        
        for line in lines:
            line = line.strip()
            
            if not line:
                continue
            
            # Определяем части песни
            if any(x in line.lower() for x in ['куплет 1:', 'verse 1:', 'куплет 1 -']):
                current_part = 'verse1'
                continue
            elif any(x in line.lower() for x in ['припев:', 'chorus:', 'припев -']):
                current_part = 'chorus'
                continue
            elif any(x in line.lower() for x in ['куплет 2:', 'verse 2:', 'куплет 2 -']):
                current_part = 'verse2'
                continue
            elif any(x in line.lower() for x in ['бридж:', 'bridge:', 'бридж -']):
                current_part = 'bridge'
                continue
            elif 'bpm' in line.lower() or 'темп' in line.lower():
                # Извлекаем BPM
                bpm_match = re.search(r'\d+', line)
                if bpm_match:
                    lyrics_parts['metadata']['bpm'] = int(bpm_match.group())
                continue
            elif 'тональность' in line.lower() or 'key' in line.lower():
                lyrics_parts['metadata']['key'] = line
                continue
            
            # Добавляем строку в соответствующую часть
            if current_part and current_part in lyrics_parts:
                lyrics_parts[current_part].append(line)
                full_lyrics.append(line)
        
        # Собираем полный текст
        lyrics_parts['full_text'] = '\n'.join(full_lyrics)
        
        return lyrics_parts
    
    async def improve_lyrics(
        self,
        original_lyrics: str,
        improvement_type: str = "general"
    ) -> str:
        """
        Улучшение существующего текста
        
        Args:
            original_lyrics: Исходный текст
            improvement_type: Тип улучшения (rhyme, emotion, rhythm, etc.)
        """
        
        improvements = {
            "rhyme": "Улучши рифмы, сделай их более интересными и неожиданными",
            "emotion": "Добавь больше эмоциональной глубины и выразительности",
            "rhythm": "Улучши ритм и размер для лучшего звучания",
            "metaphor": "Добавь красивые метафоры и образы",
            "general": "Улучши текст в целом, сделай его более профессиональным"
        }
        
        prompt = f"""
        Улучши этот текст песни:
        
        {original_lyrics}
        
        Задача: {improvements.get(improvement_type, improvements['general'])}
        
        Сохрани общий смысл и структуру, но сделай текст лучше.
        """
        
        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "Ты опытный редактор песенных текстов."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )
        
        return response.choices[0].message.content
    
    async def translate_lyrics(
        self,
        lyrics: str,
        from_lang: str,
        to_lang: str,
        maintain_rhyme: bool = True
    ) -> str:
        """Перевод текста песни с сохранением рифмы и ритма"""
        
        prompt = f"""
        Переведи текст песни с {from_lang} на {to_lang}.
        
        Текст:
        {lyrics}
        
        Требования:
        {'- Сохрани рифму и ритм оригинала' if maintain_rhyme else ''}
        - Сохрани эмоциональный посыл
        - Адаптируй культурные референсы
        - Сделай текст естественным для {to_lang} языка
        """
        
        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "Ты профессиональный переводчик песенных текстов."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )
        
        return response.choices[0].message.content