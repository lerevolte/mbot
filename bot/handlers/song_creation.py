# handlers/song_creation.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ContentType
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import io

from services.voice_service import VoiceService
from services.music_service import MusicService
from services.video_service import VideoService
from services.lyrics_service import LyricsService
from utils.stress_marks import RussianStressProcessor
from keyboards.inline import get_song_options_keyboard

router = Router()

class SongCreation(StatesGroup):
    waiting_for_voice = State()
    waiting_for_lyrics = State()
    waiting_for_style = State()
    waiting_for_stress_marks = State()
    processing = State()

voice_service = VoiceService()
music_service = MusicService()
video_service = VideoService()
lyrics_service = LyricsService()
stress_processor = RussianStressProcessor()

@router.callback_query(F.data == "create_song")
async def start_song_creation(callback: CallbackQuery, state: FSMContext):
    """Начало создания песни"""
    
    await callback.message.answer(
        "🎵 <b>Создание песни</b>\n\n"
        "Сначала мне нужно клонировать твой голос.\n"
        "Отправь голосовое сообщение длительностью 10-30 секунд.\n\n"
        "💡 <i>Совет: Говори четко и эмоционально, можно прочитать любой текст</i>",
        parse_mode="HTML"
    )
    
    await state.set_state(SongCreation.waiting_for_voice)
    await callback.answer()

@router.message(SongCreation.waiting_for_voice, content_types=[ContentType.VOICE, ContentType.AUDIO])
async def process_voice_sample(message: Message, state: FSMContext):
    """Обработка голосового образца"""
    
    status_msg = await message.answer("⏳ Анализирую твой голос...")
    
    try:
        # Скачиваем аудио
        if message.voice:
            file_id = message.voice.file_id
        else:
            file_id = message.audio.file_id
        
        file = await message.bot.get_file(file_id)
        audio_data = io.BytesIO()
        await message.bot.download_file(file.file_path, audio_data)
        audio_data.seek(0)
        
        # Клонируем голос
        voice_id = await voice_service.clone_voice(
            audio_files=[audio_data],
            name=f"user_{message.from_user.id}",
            description=f"Voice of {message.from_user.full_name}"
        )
        
        await state.update_data(voice_id=voice_id)
        
        await status_msg.edit_text(
            "✅ Голос успешно клонирован!\n\n"
            "Теперь отправь текст песни или опиши, о чем она должна быть.\n\n"
            "💡 <i>Можешь указать ударения в формате:\n"
            "слово(а) - ударение на букву 'а'\n"
            "слово[2] - ударение на 2-й слог</i>",
            parse_mode="HTML"
        )
        
        await state.set_state(SongCreation.waiting_for_lyrics)
        
    except Exception as e:
        await status_msg.edit_text(
            f"❌ Ошибка при клонировании голоса: {str(e)}\n"
            "Попробуй отправить другую запись."
        )

@router.message(SongCreation.waiting_for_lyrics)
async def process_lyrics(message: Message, state: FSMContext):
    """Обработка текста песни"""
    
    lyrics_text = message.text
    
    # Парсим ударения если есть
    clean_lyrics, custom_stresses = stress_processor.parse_user_stress_input(lyrics_text)
    
    await state.update_data(
        lyrics=clean_lyrics,
        custom_stresses=custom_stresses
    )
    
    # Показываем обработанный текст с ударениями
    processed_lyrics = stress_processor.add_stress_marks(clean_lyrics, custom_stresses)
    
    await message.answer(
        f"📝 <b>Твой текст с ударениями:</b>\n\n"
        f"<code>{processed_lyrics}</code>\n\n"
        "Если ударения расставлены неверно, отправь текст с правильными пометками.\n"
        "Или нажми 'Продолжить' если всё верно.",
        parse_mode="HTML",
        reply_markup=get_song_options_keyboard()
    )

@router.callback_query(F.data == "continue_song")
async def continue_to_style(callback: CallbackQuery, state: FSMContext):
    """Выбор стиля музыки"""
    
    styles_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎸 Рок", callback_data="style_rock")],
        [InlineKeyboardButton(text="🎹 Поп", callback_data="style_pop")],
        [InlineKeyboardButton(text="🎤 Рэп", callback_data="style_rap")],
        [InlineKeyboardButton(text="🎺 Джаз", callback_data="style_jazz")],
        [InlineKeyboardButton(text="🎻 Классика", callback_data="style_classical")],
        [InlineKeyboardButton(text="🎧 Электронная", callback_data="style_electronic")],
        [InlineKeyboardButton(text="🎵 Народная", callback_data="style_folk")]
    ])
    
    await callback.message.edit_text(
        "🎨 Выбери стиль музыки:",
        reply_markup=styles_keyboard
    )
    
    await state.set_state(SongCreation.waiting_for_style)
    await callback.answer()

@router.callback_query(F.data.startswith("style_"))
async def process_style_and_create(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора стиля и создание песни"""
    
    style = callback.data.replace("style_", "")
    await state.update_data(style=style)
    
    status_msg = await callback.message.edit_text(
        "🎵 Начинаю создание песни...\n\n"
        "Этапы:\n"
        "⏳ Генерация инструментала...\n"
        "⏳ Синтез вокала...\n"
        "⏳ Микширование...\n"
        "⏳ Мастеринг...\n\n"
        "Это займет 2-3 минуты."
    )
    
    try:
        # Получаем данные
        data = await state.get_data()
        voice_id = data['voice_id']
        lyrics = data['lyrics']
        custom_stresses = data.get('custom_stresses', {})
        
        # Этап 1: Генерация инструментала
        await status_msg.edit_text(
            "🎵 Создание песни...\n\n"
            "✅ Генерация инструментала...\n"
            "⏳ Синтез вокала...\n"
            "⏳ Микширование...\n"
            "⏳ Мастеринг..."
        )
        
        instrumental = await music_service.generate_instrumental(
            prompt=f"{style} instrumental, Russian style",
            duration=60
        )
        
        # Этап 2: Синтез вокала
        await status_msg.edit_text(
            "🎵 Создание песни...\n\n"
            "✅ Генерация инструментала\n"
            "✅ Синтез вокала...\n"
            "⏳ Микширование...\n"
            "⏳ Мастеринг..."
        )
        
        vocals = await voice_service.generate_singing_voice(
            lyrics=lyrics,
            voice_id=voice_id
        )
        
        # Этап 3: Микширование
        await status_msg.edit_text(
            "🎵 Создание песни...\n\n"
            "✅ Генерация инструментала\n"
            "✅ Синтез вокала\n"
            "✅ Микширование...\n"
            "⏳ Мастеринг..."
        )
        
        final_song = await music_service.create_full_song(
            vocals=vocals,
            instrumental=instrumental
        )
        
        # Этап 4: Финализация
        await status_msg.edit_text(
            "🎵 Создание песни...\n\n"
            "✅ Генерация инструментала\n"
            "✅ Синтез вокала\n"
            "✅ Микширование\n"
            "✅ Мастеринг\n\n"
            "🎉 Песня готова!"
        )
        
        # Сохраняем результат
        await state.update_data(song_audio=final_song)
        
        # Отправляем песню
        audio_file = io.BytesIO(final_song)
        audio_file.name = f"song_{message.from_user.id}.mp3"
        
        await callback.message.answer_audio(
            audio=audio_file,
            title="Твоя песня",
            performer="AI Music Bot",
            caption="🎵 Твоя песня готова!\n\nХочешь создать к ней видеоклип?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🎬 Создать клип", callback_data="create_video")],
                [InlineKeyboardButton(text="🔄 Создать новую песню", callback_data="create_song")],
                [InlineKeyboardButton(text="📥 Скачать", callback_data="download_song")]
            ])
        )
        
        await state.set_state(None)
        
    except Exception as e:
        await status_msg.edit_text(
            f"❌ Ошибка при создании песни: {str(e)}\n"
            "Попробуй еще раз."
        )
        await state.clear()

@router.callback_query(F.data == "create_video")
async def create_video_for_song(callback: CallbackQuery, state: FSMContext):
    """Создание видеоклипа для песни"""
    
    await callback.message.answer(
        "🎬 Опиши, каким должен быть видеоклип:\n\n"
        "Например: 'космическое путешествие', 'романтическая история', "
        "'абстрактная визуализация', 'городские пейзажи'"
    )
    
    await state.set_state(VideoCreation.waiting_for_description)
    await callback.answer()