# utils/stress_marks.py
import re
from typing import List, Dict, Tuple
import pymorphy2

class RussianStressProcessor:
    """
    Обработчик ударений для русского текста
    Использует специальный формат: удар+ение (+ после ударной гласной)
    """
    
    def __init__(self):
        self.morph = pymorphy2.MorphAnalyzer()
        # Словарь известных ударений для частых слов
        self.stress_dict = {
            'молоко': 'молок+о',
            'корова': 'кор+ова',
            'вода': 'вод+а',
            'рука': 'рук+а',
            'голова': 'голов+а',
            # Добавить больше слов
        }
        
    def add_stress_marks(self, text: str, custom_stresses: Dict[str, str] = None) -> str:
        """
        Добавляет ударения к тексту
        
        Args:
            text: Исходный текст
            custom_stresses: Словарь с кастомными ударениями от пользователя
        
        Returns:
            Текст с отмеченными ударениями
        """
        if custom_stresses:
            self.stress_dict.update(custom_stresses)
        
        words = text.split()
        processed_words = []
        
        for word in words:
            clean_word = re.sub(r'[^\w\s]', '', word.lower())
            
            if clean_word in self.stress_dict:
                # Заменяем слово на версию с ударением
                stressed = self.stress_dict[clean_word]
                # Сохраняем регистр оригинального слова
                if word[0].isupper():
                    stressed = stressed.capitalize()
                processed_words.append(word.replace(clean_word, stressed))
            else:
                processed_words.append(word)
        
        return ' '.join(processed_words)
    
    def parse_user_stress_input(self, text: str) -> Tuple[str, Dict[str, str]]:
        """
        Парсит текст пользователя с ударениями
        Формат: слово(ударение на букву А) или слово[3] (ударение на 3-й слог)
        
        Returns:
            Чистый текст и словарь ударений
        """
        stress_pattern = r'(\w+)\(([а-яА-Я])\)'  # слово(а)
        position_pattern = r'(\w+)\[(\d+)\]'     # слово[2]
        
        custom_stresses = {}
        
        # Обработка ударений по букве
        for match in re.finditer(stress_pattern, text):
            word = match.group(1)
            stress_letter = match.group(2).lower()
            
            # Находим позицию буквы и добавляем +
            stressed_word = self._add_stress_after_letter(word, stress_letter)
            if stressed_word:
                custom_stresses[word.lower()] = stressed_word
        
        # Обработка ударений по позиции
        for match in re.finditer(position_pattern, text):
            word = match.group(1)
            position = int(match.group(2))
            
            stressed_word = self._add_stress_at_position(word, position)
            if stressed_word:
                custom_stresses[word.lower()] = stressed_word
        
        # Убираем метки из текста
        clean_text = re.sub(stress_pattern, r'\1', text)
        clean_text = re.sub(position_pattern, r'\1', clean_text)
        
        return clean_text, custom_stresses
    
    def _add_stress_after_letter(self, word: str, letter: str) -> str:
        """Добавляет + после указанной гласной"""
        vowels = 'аеёиоуыэюя'
        letter = letter.lower()
        
        if letter not in vowels:
            return None
        
        # Находим последнее вхождение буквы
        for i in range(len(word) - 1, -1, -1):
            if word[i].lower() == letter:
                return word[:i+1] + '+' + word[i+1:]
        
        return None
    
    def _add_stress_at_position(self, word: str, position: int) -> str:
        """Добавляет + после гласной в указанном слоге"""
        vowels = 'аеёиоуыэюя'
        syllable_count = 0
        
        for i, char in enumerate(word):
            if char.lower() in vowels:
                syllable_count += 1
                if syllable_count == position:
                    return word[:i+1] + '+' + word[i+1:]
        
        return None

# Пример для SSML формата (для некоторых TTS систем)
class SSMLProcessor:
    """Конвертер в SSML формат для улучшенного произношения"""
    
    @staticmethod
    def text_to_ssml(text: str, stress_marks: Dict[str, str] = None) -> str:
        """
        Конвертирует текст в SSML с указанием ударений и пауз
        """
        ssml = '<speak>'
        
        # Добавляем паузы между строками
        lines = text.split('\n')
        for i, line in enumerate(lines):
            if stress_marks:
                for word, stressed in stress_marks.items():
                    # Заменяем слова на фонетическое произношение
                    line = line.replace(
                        word,
                        f'<phoneme alphabet="ipa" ph="{stressed}">{word}</phoneme>'
                    )
            
            ssml += f'{line}'
            if i < len(lines) - 1:
                ssml += '<break time="500ms"/>'
        
        ssml += '</speak>'
        return ssml