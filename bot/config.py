# config.py
from pydantic import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Telegram
    TELEGRAM_BOT_TOKEN: str
    
    # AI Services
    ELEVENLABS_API_KEY: str
    REPLICATE_API_TOKEN: str
    OPENAI_API_KEY: str
    RUNWAY_API_KEY: Optional[str] = None
    
    # Database
    DATABASE_URL: str = "postgresql://user:pass@localhost/musicbot"
    REDIS_URL: str = "redis://localhost:6379"
    
    # File Storage
    UPLOAD_PATH: str = "./uploads"
    OUTPUT_PATH: str = "./outputs"
    
    # Limits
    MAX_SONG_DURATION: int = 120  # секунды
    MAX_VIDEO_DURATION: int = 60   # секунды
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB
    
    class Config:
        env_file = ".env"

settings = Settings()