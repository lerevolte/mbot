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