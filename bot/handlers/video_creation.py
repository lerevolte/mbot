# handlers/video_creation.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from services.video_service import VideoService
from services.lyrics_service import LyricsService
from database.connection import get_session, get_user
from database.models import Video, Song

router = Router()

class VideoCreation(StatesGroup):
    waiting_for_description = State()
    waiting_for_style = State()
    processing = State()

video_service = VideoService()
lyrics_service = LyricsService()

@router.callback_query(F.data == "create_video_only")
async def create_video_standalone(callback: CallbackQuery, state: FSMContext):
    """Создание видео без песни"""
    
    await callback.message.edit_text(
        "🎬 <b>Создание видео</b>\n\n"
        "Опиши, какое видео ты хочешь создать.\n\n"
        "Примеры:\n"
        "• Космическое путешествие с яркими туманностями\n"
        "• Прогулка по осеннему лесу\n"
        "• Абстрактная визуализация с неоновыми цветами\n"
        "• Подводный мир с кораллами и рыбами\n\n"
        "Отправь описание:",
        parse_mode="HTML"
    )
    
    await state.set_state(VideoCreation.waiting_for_description)
    await callback.answer()

@router.message(VideoCreation.waiting_for_description)
async def process_video_description(message: Message, state: FSMContext):
    """Обработка описания видео"""
    
    description = message.text
    await state.update_data(video_description=description)
    
    # Клавиатура выбора стиля
    style_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Кинематографичный", callback_data="vstyle_cinematic")],
        [InlineKeyboardButton(text="🎨 Художественный", callback_data="vstyle_artistic")],
        [InlineKeyboardButton(text="🌈 Психоделический", callback_data="vstyle_psychedelic")],
        [InlineKeyboardButton(text="📷 Реалистичный", callback_data="vstyle_realistic")],
        [InlineKeyboardButton(text="🇯🇵 Аниме", callback_data="vstyle_anime")],
        [InlineKeyboardButton(text="🎮 Киберпанк", callback_data="vstyle_cyberpunk")],
        [InlineKeyboardButton(text="🏰 Фэнтези", callback_data="vstyle_fantasy")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back")]
    ])
    
    await message.answer(
        "Выбери визуальный стиль:",
        reply_markup=style_keyboard
    )
    
    await state.set_state(VideoCreation.waiting_for_style)

@router.callback_query(F.data.startswith("vstyle_"))
async def process_video_style(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора стиля и создание видео"""
    
    style = callback.data.replace("vstyle_", "")
    await state.update_data(video_style=style)
    
    # Опции для видео
    options_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="30 сек", callback_data="vdur_30"),
            InlineKeyboardButton(text="60 сек", callback_data="vdur_60")
        ],
        [
            InlineKeyboardButton(text="16:9", callback_data="vratio_16_9"),
            InlineKeyboardButton(text="9:16", callback_data="vratio_9_16"),
            InlineKeyboardButton(text="1:1", callback_data="vratio_1_1")
        ],
        [InlineKeyboardButton(text="✅ Создать", callback_data="create_video_now")]
    ])
    
    await callback.message.edit_text(
        "⚙️ <b>Настройки видео:</b>\n\n"
        "Выбери длительность и соотношение сторон:",
        parse_mode="HTML",
        reply_markup=options_keyboard
    )
    
    # Устанавливаем дефолтные значения
    await state.update_data(
        video_duration=30,
        video_ratio="16:9"
    )
    
    await callback.answer()

@router.callback_query(F.data.startswith("vdur_"))
async def set_video_duration(callback: CallbackQuery, state: FSMContext):
    """Установка длительности видео"""
    duration = int(callback.data.split("_")[1])
    await state.update_data(video_duration=duration)
    await callback.answer(f"Длительность: {duration} секунд", show_alert=False)

@router.callback_query(F.data.startswith("vratio_"))
async def set_video_ratio(callback: CallbackQuery, state: FSMContext):
    """Установка соотношения сторон"""
    ratio = callback.data.replace("vratio_", "").replace("_", ":")
    await state.update_data(video_ratio=ratio)
    await callback.answer(f"Соотношение: {ratio}", show_alert=False)

@router.callback_query(F.data == "create_video_now")
async def create_video_final(callback: CallbackQuery, state: FSMContext):
    """Финальное создание видео"""
    
    data = await state.get_data()
    
    status_msg = await callback.message.edit_text(
        "🎬 <b>Генерация видео началась!</b>\n\n"
        "⏳ Создаю ключевые кадры...\n"
        "⏳ Генерирую переходы...\n"
        "⏳ Рендеринг видео...\n\n"
        "Это займет 3-5 минут.",
        parse_mode="HTML"
    )
    
    try:
        # Генерируем видео
        video_data = await video_service.generate_music_video(
            prompt=data['video_description'],
            style=data['video_style'],
            duration=data['video_duration'],
            aspect_ratio=data['video_ratio']
        )
        
        # Сохраняем в БД
        user = await get_user(callback.from_user.id)
        
        async with get_session() as session:
            video = Video(
                user_id=user.id,
                title=f"Видео {datetime.now().strftime('%d.%m.%Y')}",
                description=data['video_description'],
                prompt=data['video_description'],
                style=data['video_style'],
                duration=data['video_duration'],
                aspect_ratio=data['video_ratio']
            )
            session.add(video)
            await session.commit()
        
        # Отправляем видео
        await callback.message.answer_video(
            video=video_data,
            caption=(
                f"🎬 <b>Видео готово!</b>\n\n"
                f"📝 Описание: {data['video_description'][:100]}...\n"
                f"🎨 Стиль: {data['video_style']}\n"
                f"⏱ Длительность: {data['video_duration']} сек\n"
                f"📐 Формат: {data['video_ratio']}\n\n"
                f"Хочешь добавить музыку к этому видео?"
            ),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🎵 Добавить музыку", callback_data="add_music_to_video")],
                [InlineKeyboardButton(text="📥 Скачать", callback_data="download_video")],
                [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")]
            ])
        )
        
        await state.clear()
        
    except Exception as e:
        await status_msg.edit_text(
            f"❌ Ошибка при создании видео: {str(e)}\n"
            "Попробуй еще раз с другим описанием."
        )
        await state.clear()