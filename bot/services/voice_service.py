# services/voice_service.py
import aiohttp
import asyncio
from typing import Optional, Dict, BinaryIO
import io

from config import settings
from utils.stress_marks import RussianStressProcessor, SSMLProcessor

class VoiceService:
    """
    Сервис для работы с голосом через ElevenLabs
    """
    
    def __init__(self):
        self.api_key = settings.ELEVENLABS_API_KEY
        self.base_url = "https://api.elevenlabs.io/v1"
        self.stress_processor = RussianStressProcessor()
        self.ssml_processor = SSMLProcessor()
        
    async def clone_voice(
        self, 
        audio_files: List[BinaryIO],
        name: str,
        description: str = "Russian voice"
    ) -> str:
        """
        Клонирование голоса из аудиофайлов
        
        Args:
            audio_files: Список аудиофайлов с примерами голоса
            name: Название голоса
            description: Описание
            
        Returns:
            voice_id для дальнейшего использования
        """
        headers = {
            "xi-api-key": self.api_key
        }
        
        data = aiohttp.FormData()
        data.add_field('name', name)
        data.add_field('description', description)
        
        # Добавляем все аудиофайлы
        for i, audio_file in enumerate(audio_files):
            data.add_field(
                f'files',
                audio_file,
                filename=f'voice_sample_{i}.mp3'
            )
        
        # Настройки для русского языка
        data.add_field('labels', '{"language": "ru"}')
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/voices/add",
                headers=headers,
                data=data
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['voice_id']
                else:
                    error = await response.text()
                    raise Exception(f"Voice cloning failed: {error}")
    
    async def generate_speech(
        self,
        text: str,
        voice_id: str,
        with_stress_marks: bool = True,
        custom_stresses: Dict[str, str] = None,
        model: str = "eleven_multilingual_v2",
        output_format: str = "mp3_44100_128"
    ) -> bytes:
        """
        Генерация речи с клонированным голосом
        
        Args:
            text: Текст для озвучки
            voice_id: ID клонированного голоса
            with_stress_marks: Использовать ли обработку ударений
            custom_stresses: Кастомные ударения от пользователя
            
        Returns:
            Аудио в байтах
        """
        
        # Обработка ударений если нужно
        if with_stress_marks:
            text = self.stress_processor.add_stress_marks(text, custom_stresses)
        
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "text": text,
            "model_id": model,
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
                "style": 0.0,
                "use_speaker_boost": True
            },
            "pronunciation_dictionary_locators": []  # Можно добавить словарь произношений
        }
        
        # Если текст содержит SSML теги
        if '<speak>' in text:
            payload["enable_ssml"] = True
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/text-to-speech/{voice_id}/stream",
                headers=headers,
                json=payload,
                params={"output_format": output_format}
            ) as response:
                if response.status == 200:
                    audio_data = await response.read()
                    return audio_data
                else:
                    error = await response.text()
                    raise Exception(f"Speech generation failed: {error}")
    
    async def get_voice_settings(self, voice_id: str) -> Dict:
        """Получение настроек голоса"""
        headers = {"xi-api-key": self.api_key}
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{self.base_url}/voices/{voice_id}/settings",
                headers=headers
            ) as response:
                return await response.json()
    
    async def generate_singing_voice(
        self,
        lyrics: str,
        voice_id: str,
        melody_reference: Optional[bytes] = None,
        tempo: int = 120,
        key: str = "C_major"
    ) -> bytes:
        """
        Генерация поющего голоса (экспериментальная функция)
        Использует особые настройки для пения
        """
        
        # Подготавливаем текст с метками для пения
        singing_text = self._prepare_lyrics_for_singing(lyrics)
        
        # Специальные настройки для пения
        singing_settings = {
            "stability": 0.3,  # Меньше стабильности для большей выразительности
            "similarity_boost": 0.85,
            "style": 0.7,  # Больше стиля для эмоциональности
            "use_speaker_boost": True
        }
        
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "text": singing_text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": singing_settings
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/text-to-speech/{voice_id}/stream",
                headers=headers,
                json=payload,
                params={"output_format": "mp3_44100_128"}
            ) as response:
                if response.status == 200:
                    return await response.read()
                else:
                    raise Exception("Failed to generate singing voice")
    
    def _prepare_lyrics_for_singing(self, lyrics: str) -> str:
        """
        Подготовка текста для пения с паузами и эмфазами
        """
        lines = lyrics.split('\n')
        prepared = []
        
        for line in lines:
            if line.strip():
                # Добавляем паузы и интонации
                prepared.append(f"{line}...")  # Пауза в конце строки
            else:
                prepared.append("...")  # Длинная пауза между куплетами
        
        return '\n'.join(prepared)