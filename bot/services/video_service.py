# services/video_service.py
import aiohttp
import asyncio
from typing import Optional, List
import io
import subprocess
import tempfile
import os

from config import settings

class VideoService:
    """
    Сервис для генерации видео и создания клипов
    """
    
    def __init__(self):
        self.replicate_token = settings.REPLICATE_API_TOKEN
        self.runway_key = settings.RUNWAY_API_KEY
        
    async def generate_music_video(
        self,
        prompt: str,
        style: str = "music video",
        duration: int = 30,
        aspect_ratio: str = "16:9"
    ) -> bytes:
        """
        Генерация видео через Stable Video Diffusion или AnimateDiff
        """
        
        # Улучшаем промпт для видео
        video_prompt = self._enhance_video_prompt(prompt, style)
        
        # Генерируем ключевые кадры
        keyframes = await self._generate_keyframes(video_prompt, duration)
        
        # Создаем видео из кадров
        video = await self._create_video_from_frames(keyframes, duration)
        
        return video
    
    async def create_music_clip(
        self,
        audio: bytes,
        video: bytes,
        lyrics: Optional[str] = None,
        add_subtitles: bool = True
    ) -> bytes:
        """
        Создание музыкального клипа с синхронизацией аудио и видео
        """
        
        # Сохраняем временные файлы
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as audio_file:
            audio_file.write(audio)
            audio_path = audio_file.name
        
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as video_file:
            video_file.write(video)
            video_path = video_file.name
        
        try:
            # Путь для выходного файла
            output_path = tempfile.mktemp(suffix='.mp4')
            
            # Базовая команда FFmpeg
            ffmpeg_cmd = [
                'ffmpeg',
                '-i', video_path,
                '-i', audio_path,
                '-c:v', 'libx264',
                '-c:a', 'aac',
                '-b:a', '192k',
                '-preset', 'medium',
                '-crf', '23',
                '-map', '0:v:0',
                '-map', '1:a:0',
                '-shortest'
            ]
            
            # Добавляем субтитры если нужно
            if add_subtitles and lyrics:
                subtitle_path = await self._create_subtitles(lyrics, audio)
                ffmpeg_cmd.extend([
                    '-vf', f"subtitles={subtitle_path}:force_style='FontSize=24,PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,Outline=2'"
                ])
            
            ffmpeg_cmd.append(output_path)
            
            # Выполняем команду
            process = await asyncio.create_subprocess_exec(
                *ffmpeg_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"FFmpeg error: {stderr.decode()}")
            
            # Читаем результат
            with open(output_path, 'rb') as f:
                result = f.read()
            
            return result
            
        finally:
            # Удаляем временные файлы
            for path in [audio_path, video_path, output_path]:
                if os.path.exists(path):
                    os.unlink(path)
    
    async def _generate_keyframes(
        self,
        prompt: str,
        duration: int,
        fps: int = 8
    ) -> List[bytes]:
        """Генерация ключевых кадров для видео"""
        
        num_frames = duration * fps
        frames = []
        
        # Используем SDXL для генерации кадров
        for i in range(0, num_frames, 30):  # Генерируем каждый 30-й кадр
            frame_prompt = f"{prompt}, frame {i}/{num_frames}"
            
            output = await self._run_replicate(
                model="stability-ai/sdxl:39ed52f2a78e934b3ba6e2a89f5b1c712de7dfea535525255b1aa35c5565e08b",
                input={
                    "prompt": frame_prompt,
                    "negative_prompt": "blurry, low quality, distorted",
                    "width": 1024,
                    "height": 576,
                    "num_outputs": 1,
                    "scheduler": "K_EULER",
                    "num_inference_steps": 25,
                    "guidance_scale": 7.5
                }
            )
            
            async with aiohttp.ClientSession() as session:
                async with session.get(output[0]) as response:
                    frames.append(await response.read())
        
        return frames
    
    async def _create_video_from_frames(
        self,
        frames: List[bytes],
        duration: int,
        fps: int = 30
    ) -> bytes:
        """Создание видео из кадров с интерполяцией"""
        
        # Используем Stable Video Diffusion для создания видео
        # Или AnimateDiff для анимации
        
        output = await self._run_replicate(
            model="stability-ai/stable-video-diffusion:3f0457e4619daac51203dedb472816fd4af51f3149fa7a9e0b5ffcf1b8172438",
            input={
                "input_image": frames[0],  # Первый кадр
                "frames_per_second": fps,
                "motion_bucket_id": 127,
                "cond_aug": 0.02,
                "decoding_t": 1,
                "seed": -1
            }
        )
        
        async with aiohttp.ClientSession() as session:
            async with session.get(output) as response:
                return await response.read()
    
    async def _create_subtitles(
        self,
        lyrics: str,
        audio: bytes
    ) -> str:
        """Создание файла субтитров SRT"""
        
        # Анализируем аудио для определения тайминга
        # Это упрощенная версия - в реальности нужно использовать
        # speech recognition для точной синхронизации
        
        lines = lyrics.strip().split('\n')
        duration_per_line = 3.0  # Примерно 3 секунды на строку
        
        srt_content = []
        for i, line in enumerate(lines):
            if line.strip():
                start_time = i * duration_per_line
                end_time = start_time + duration_per_line
                
                srt_content.append(f"{i+1}")
                srt_content.append(f"{self._format_time(start_time)} --> {self._format_time(end_time)}")
                srt_content.append(line.strip())
                srt_content.append("")
        
        # Сохраняем в файл
        subtitle_path = tempfile.mktemp(suffix='.srt')
        with open(subtitle_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(srt_content))
        
        return subtitle_path
    
    def _format_time(self, seconds: float) -> str:
        """Форматирование времени для SRT"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
    
    def _enhance_video_prompt(self, prompt: str, style: str) -> str:
        """Улучшение промпта для генерации видео"""
        
        style_presets = {
            "music video": "cinematic music video, dynamic camera movement, professional lighting",
            "lyric video": "animated text, kinetic typography, abstract backgrounds",
            "anime": "anime style, cel shaded, vibrant colors",
            "realistic": "photorealistic, 8k quality, cinematic lighting"
        }
        
        enhancement = style_presets.get(style, "high quality video")
        return f"{prompt}, {enhancement}"
    
    async def _run_replicate(self, model: str, input: dict) -> any:
        """Запуск модели на Replicate"""
        
        headers = {
            "Authorization": f"Token {self.replicate_token}",
            "Content-Type": "application/json"
        }
        
        model_version = model.split(":")[1] if ":" in model else model
        
        async with aiohttp.ClientSession() as session:
            # Создаем предсказание
            async with session.post(
                "https://api.replicate.com/v1/predictions",
                headers=headers,
                json={"version": model_version, "input": input}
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