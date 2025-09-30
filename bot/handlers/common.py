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