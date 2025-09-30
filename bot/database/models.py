from sqlalchemy import Column, Integer, String, DateTime, Float, Text, Boolean, ForeignKey, LargeBinary
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, index=True)
    username = Column(String(255))
    full_name = Column(String(255))
    language_code = Column(String(10), default='ru')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Отношения
    voice_profiles = relationship("VoiceProfile", back_populates="user", cascade="all, delete-orphan")
    songs = relationship("Song", back_populates="user", cascade="all, delete-orphan")
    videos = relationship("Video", back_populates="user", cascade="all, delete-orphan")

class VoiceProfile(Base):
    __tablename__ = 'voice_profiles'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    elevenlabs_voice_id = Column(String(255), unique=True)
    name = Column(String(255))
    description = Column(Text)
    sample_file_path = Column(String(500))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Отношения
    user = relationship("User", back_populates="voice_profiles")
    songs = relationship("Song", back_populates="voice_profile")

class Song(Base):
    __tablename__ = 'songs'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    voice_profile_id = Column(Integer, ForeignKey('voice_profiles.id'), nullable=True)
    
    title = Column(String(255))
    lyrics = Column(Text)
    lyrics_with_stress = Column(Text)  # Текст с ударениями
    style = Column(String(100))
    duration = Column(Float)
    
    # Пути к файлам
    instrumental_path = Column(String(500))
    vocals_path = Column(String(500))
    final_song_path = Column(String(500))
    
    # Метаданные
    tempo = Column(Integer)
    key_signature = Column(String(20))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Отношения
    user = relationship("User", back_populates="songs")
    voice_profile = relationship("VoiceProfile", back_populates="songs")
    videos = relationship("Video", back_populates="song")

class Video(Base):
    __tablename__ = 'videos'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    song_id = Column(Integer, ForeignKey('songs.id'), nullable=True)
    
    title = Column(String(255))
    description = Column(Text)
    prompt = Column(Text)
    style = Column(String(100))
    duration = Column(Float)
    
    video_path = Column(String(500))
    thumbnail_path = Column(String(500))
    
    has_subtitles = Column(Boolean, default=False)
    aspect_ratio = Column(String(20), default='16:9')
    resolution = Column(String(20), default='1920x1080')
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Отношения
    user = relationship("User", back_populates="videos")
    song = relationship("Song", back_populates="videos")