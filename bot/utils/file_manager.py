import os
import aiofiles
import hashlib
from pathlib import Path
from typing import Optional, BinaryIO
import shutil
from datetime import datetime

from config import settings

class FileManager:
    """Менеджер для работы с файлами"""
    
    def __init__(self):
        self.upload_path = Path(settings.UPLOAD_PATH)
        self.output_path = Path(settings.OUTPUT_PATH)
        
        # Создаем директории если их нет
        self.upload_path.mkdir(parents=True, exist_ok=True)
        self.output_path.mkdir(parents=True, exist_ok=True)
    
    async def save_upload(
        self,
        file_data: bytes,
        user_id: int,
        file_type: str = "audio"
    ) -> str:
        """
        Сохранение загруженного файла
        
        Returns:
            Путь к сохраненному файлу
        """
        
        # Генерируем уникальное имя
        file_hash = hashlib.md5(file_data).hexdigest()[:8]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Определяем расширение
        extensions = {
            "audio": ".mp3",
            "voice": ".mp3",
            "video": ".mp4",
            "image": ".jpg"
        }
        ext = extensions.get(file_type, ".bin")
        
        # Создаем путь
        user_dir = self.upload_path / str(user_id)
        user_dir.mkdir(exist_ok=True)
        
        filename = f"{file_type}_{timestamp}_{file_hash}{ext}"
        file_path = user_dir / filename
        
        # Сохраняем файл
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(file_data)
        
        return str(file_path)
    
    async def save_output(
        self,
        file_data: bytes,
        user_id: int,
        output_type: str,
        metadata: Optional[dict] = None
    ) -> str:
        """
        Сохранение результата генерации
        
        Args:
            file_data: Данные файла
            user_id: ID пользователя
            output_type: Тип результата (song, video, etc.)
            metadata: Дополнительные метаданные
            
        Returns:
            Путь к файлу
        """
        
        # Создаем директорию пользователя
        user_dir = self.output_path / str(user_id) / output_type
        user_dir.mkdir(parents=True, exist_ok=True)
        
        # Генерируем имя файла
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if metadata and 'title' in metadata:
            # Безопасное имя из названия
            safe_title = "".join(c for c in metadata['title'] if c.isalnum() or c in ' -_')[:30]
            filename = f"{safe_title}_{timestamp}"
        else:
            filename = f"{output_type}_{timestamp}"
        
        # Определяем расширение
        ext = '.mp3' if output_type in ['song', 'vocals'] else '.mp4'
        file_path = user_dir / f"{filename}{ext}"
        
        # Сохраняем файл
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(file_data)
        
        # Сохраняем метаданные если есть
        if metadata:
            meta_path = file_path.with_suffix('.json')
            import json
            async with aiofiles.open(meta_path, 'w') as f:
                await f.write(json.dumps(metadata, ensure_ascii=False, indent=2))
        
        return str(file_path)
    
    async def get_file_size(self, file_path: str) -> int:
        """Получение размера файла в байтах"""
        return os.path.getsize(file_path)
    
    async def delete_file(self, file_path: str) -> bool:
        """Удаление файла"""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
        except Exception:
            return False
        return False
    
    async def cleanup_old_files(self, days: int = 7):
        """Удаление старых файлов"""
        from datetime import timedelta
        
        cutoff_time = datetime.now() - timedelta(days=days)
        
        for root, dirs, files in os.walk(self.upload_path):
            for file in files:
                file_path = Path(root) / file
                
                # Проверяем время модификации
                if datetime.fromtimestamp(file_path.stat().st_mtime) < cutoff_time:
                    try:
                        file_path.unlink()
                    except Exception:
                        pass
    
    async def get_user_storage_size(self, user_id: int) -> dict:
        """Получение информации о занятом месте пользователя"""
        
        total_size = 0
        file_count = 0
        
        # Проверяем uploads
        user_upload_dir = self.upload_path / str(user_id)
        if user_upload_dir.exists():
            for file in user_upload_dir.rglob('*'):
                if file.is_file():
                    total_size += file.stat().st_size
                    file_count += 1
        
        # Проверяем outputs
        user_output_dir = self.output_path / str(user_id)
        if user_output_dir.exists():
            for file in user_output_dir.rglob('*'):
                if file.is_file():
                    total_size += file.stat().st_size
                    file_count += 1
        
        return {
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'file_count': file_count
        }