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