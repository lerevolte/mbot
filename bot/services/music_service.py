# services/music_service.py
import replicate
import aiohttp
import asyncio
from typing import Optional, Dict
import io

from config import settings
from services.audio_processor import AudioProcessor

class MusicService:
    """
    Сервис для генерации музыки через Replicate
    """
    
    def __init__(self):
        self.replicate_token = settings.REPLICATE_API_TOKEN
        self.audio_processor = AudioProcessor()
        
    async def generate_instrumental(
        self,
        prompt: str,
        duration: int = 30,
        temperature: float = 1.0
    ) -> bytes:
        """
        Генерация инструментальной музыки через MusicGen
        
        Args:
            prompt: Описание стиля музыки
            duration: Длительность в секундах
            temperature: Креативность (0.0 - 1.5)
            
        Returns:
            Аудио в байтах
        """
        
        # Улучшаем промпт для лучшего результата
        enhanced_prompt = self._enhance_music_prompt(prompt)
        
        # Используем Replicate API
        output = await self._run_replicate(
            model="meta/musicgen:b05b1dff1d8c6dc63d14b0cdb42135378dcb87f6373b0d3d341ede46e59e2b38",
            input={
                "prompt": enhanced_prompt,
                "duration": duration,
                "temperature": temperature,
                "top_k": 250,
                "top_p": 0.95,
                "classifier_free_guidance": 3.0,
                "output_format": "mp3",
                "seed": -1
            }
        )
        
        # Скачиваем результат
        async with aiohttp.ClientSession() as session:
            async with session.get(output) as response:
                return await response.read()
    
    async def create_full_song(
        self,
        vocals: bytes,
        instrumental: bytes,
        mixing_params: Optional[Dict] = None
    ) -> bytes:
        """
        Создание полной песни из вокала и инструментала
        
        Args:
            vocals: Вокальная партия
            instrumental: Инструментальная партия
            mixing_params: Параметры микширования
            
        Returns:
            Готовая песня
        """
        
        if mixing_params is None:
            mixing_params = {
                "vocal_volume": 0.8,
                "instrumental_volume": 0.6,
                "reverb": 0.3,
                "compression": True,
                "auto_tune": True,
                "normalize": True
            }
        
        # Микшируем треки
        mixed = await self.audio_processor.mix_tracks(
            vocals=vocals,
            instrumental=instrumental,
            **mixing_params
        )
        
        # Мастеринг
        mastered = await self.audio_processor.master_track(mixed)
        
        return mastered
    
    def _enhance_music_prompt(self, prompt: str) -> str:
        """Улучшение промпта для генерации музыки"""
        
        # Добавляем технические детали для лучшего результата
        enhancements = []
        
        # Определяем язык и стиль
        if any(word in prompt.lower() for word in ['русский', 'russian', 'россия']):
            enhancements.append("eastern european folk influences")
        
        # Добавляем музыкальные характеристики
        if 'грустн' in prompt.lower() or 'sad' in prompt.lower():
            enhancements.append("minor key, slow tempo, emotional")
        elif 'весел' in prompt.lower() or 'happy' in prompt.lower():
            enhancements.append("major key, upbeat tempo, cheerful")
        
        # Добавляем качественные характеристики
        enhancements.append("high quality, studio recording, professional mix")
        
        if enhancements:
            return f"{prompt}, {', '.join(enhancements)}"
        return prompt
    
    async def _run_replicate(self, model: str, input: dict) -> str:
        """Запуск модели на Replicate"""
        
        headers = {
            "Authorization": f"Token {self.replicate_token}",
            "Content-Type": "application/json"
        }
        
        async with aiohttp.ClientSession() as session:
            # Создаем предсказание
            async with session.post(
                "https://api.replicate.com/v1/predictions",
                headers=headers,
                json={"version": model.split(":")[1], "input": input}
            ) as response:
                prediction = await response.json()
                prediction_id = prediction["id"]
            
            # Ждем результат
            while True:
                async with session.get(
                    f"https://api.replicate.com/v1/predictions/{prediction_id}",
                    headers=headers
                ) as response:
                    result = await response.json()
                    
                    if result["status"] == "succeeded":
                        return result["output"]
                    elif result["status"] == "failed":
                        raise Exception(f"Prediction failed: {result.get('error')}")
                    
                await asyncio.sleep(2)