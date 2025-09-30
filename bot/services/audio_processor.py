# services/audio_processor.py
import numpy as np
import librosa
import soundfile as sf
import io
from typing import Optional, Tuple
import pyloudnorm as pyln
import pyrubberband as pyrb

class AudioProcessor:
    """
    Продвинутая обработка аудио для создания качественных песен
    """
    
    def __init__(self):
        self.sample_rate = 44100
        
    async def mix_tracks(
        self,
        vocals: bytes,
        instrumental: bytes,
        vocal_volume: float = 0.8,
        instrumental_volume: float = 0.6,
        reverb: float = 0.3,
        compression: bool = True,
        auto_tune: bool = True,
        normalize: bool = True
    ) -> bytes:
        """
        Профессиональное микширование треков
        """
        
        # Загружаем аудио
        vocal_data, vocal_sr = librosa.load(io.BytesIO(vocals), sr=self.sample_rate)
        inst_data, inst_sr = librosa.load(io.BytesIO(instrumental), sr=self.sample_rate)
        
        # Синхронизация по темпу
        vocal_data, inst_data = await self._sync_tempo(vocal_data, inst_data)
        
        # Автотюн для вокала (если нужно)
        if auto_tune:
            vocal_data = await self._apply_autotune(vocal_data)
        
        # Применяем эффекты к вокалу
        if reverb > 0:
            vocal_data = await self._apply_reverb(vocal_data, reverb)
        
        # Компрессия
        if compression:
            vocal_data = await self._apply_compression(vocal_data)
            inst_data = await self._apply_compression(inst_data, ratio=2.0)
        
        # Эквализация
        vocal_data = await self._apply_eq(vocal_data, 'vocal')
        inst_data = await self._apply_eq(inst_data, 'instrumental')
        
        # Применяем громкость
        vocal_data *= vocal_volume
        inst_data *= instrumental_volume
        
        # Выравниваем длину
        target_length = max(len(vocal_data), len(inst_data))
        vocal_data = np.pad(vocal_data, (0, target_length - len(vocal_data)))
        inst_data = np.pad(inst_data, (0, target_length - len(inst_data)))
        
        # Микшируем
        mixed = vocal_data + inst_data
        
        # Нормализация
        if normalize:
            mixed = await self._normalize_loudness(mixed)
        
        # Конвертируем в байты
        output_buffer = io.BytesIO()
        sf.write(output_buffer, mixed, self.sample_rate, format='mp3', subtype='mp3')
        output_buffer.seek(0)
        
        return output_buffer.read()
    
    async def _sync_tempo(
        self,
        vocal: np.ndarray,
        instrumental: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Синхронизация темпа вокала и инструментала"""
        
        # Определяем темп инструментала
        tempo, beats = librosa.beat.beat_track(y=instrumental, sr=self.sample_rate)
        
        # Определяем темп вокала
        vocal_tempo, vocal_beats = librosa.beat.beat_track(y=vocal, sr=self.sample_rate)
        
        # Если темпы сильно отличаются, корректируем вокал
        if abs(tempo - vocal_tempo) > 5:
            stretch_ratio = tempo / vocal_tempo
            vocal = pyrb.time_stretch(vocal, self.sample_rate, stretch_ratio)
        
        return vocal, instrumental
    
    async def _apply_autotune(
        self,
        audio: np.ndarray,
        reference_pitch: Optional[float] = None
    ) -> np.ndarray:
        """Применение автотюна к вокалу"""
        
        # Определяем питч
        pitches, magnitudes = librosa.piptrack(y=audio, sr=self.sample_rate)
        
        # Находим основную частоту
        pitch_values = []
        for t in range(pitches.shape[1]):
            index = magnitudes[:, t].argmax()
            pitch = pitches[index, t]
            if pitch > 0:
                pitch_values.append(pitch)
        
        if not pitch_values:
            return audio
        
        # Определяем целевую ноту
        median_pitch = np.median(pitch_values)
        
        # Корректируем питч к ближайшей ноте
        corrected_audio = pyrb.pitch_shift(
            audio,
            self.sample_rate,
            self._get_pitch_correction(median_pitch)
        )
        
        return corrected_audio
    
    async def _apply_reverb(
        self,
        audio: np.ndarray,
        amount: float = 0.3
    ) -> np.ndarray:
        """Применение реверберации"""
        
        # Простая реверберация через конволюцию
        ir_length = int(0.5 * self.sample_rate)  # 0.5 секунды
        ir = np.random.randn(ir_length) * np.exp(-3 * np.linspace(0, 1, ir_length))
        
        # Применяем конволюцию
        reverb_audio = np.convolve(audio, ir, mode='same')
        
        # Микшируем с оригиналом
        return audio * (1 - amount) + reverb_audio * amount
    
    async def _apply_compression(
        self,
        audio: np.ndarray,
        threshold: float = -20.0,
        ratio: float = 4.0
    ) -> np.ndarray:
        """Применение компрессии"""
        
        # Конвертируем в dB
        audio_db = 20 * np.log10(np.abs(audio) + 1e-10)
        
        # Применяем компрессию
        compressed_db = np.where(
            audio_db > threshold,
            threshold + (audio_db - threshold) / ratio,
            audio_db
        )
        
        # Конвертируем обратно
        compressed = np.sign(audio) * (10 ** (compressed_db / 20))
        
        return compressed
    
    async def _apply_eq(
        self,
        audio: np.ndarray,
        preset: str = 'flat'
    ) -> np.ndarray:
        """Применение эквализации"""
        
        if preset == 'vocal':
            # Усиливаем частоты голоса
            # Вырезаем низкие частоты (< 80 Hz)
            audio = librosa.effects.preemphasis(audio, coef=0.97)
            
        elif preset == 'instrumental':
            # Делаем место для вокала
            # Небольшой вырез в среднем диапазоне
            pass
        
        return audio
    
    async def _normalize_loudness(
        self,
        audio: np.ndarray,
        target_loudness: float = -14.0
    ) -> np.ndarray:
        """Нормализация громкости по LUFS"""
        
        # Измеряем текущую громкость
        meter = pyln.Meter(self.sample_rate)
        loudness = meter.integrated_loudness(audio)
        
        # Нормализуем
        # Нормализуем
        normalized = pyln.normalize.loudness(audio, loudness, target_loudness)
        
        # Предотвращаем клиппинг
        if np.max(np.abs(normalized)) > 1.0:
            normalized = normalized / np.max(np.abs(normalized))
        
        return normalized
    
    async def master_track(self, audio: bytes) -> bytes:
        """Финальный мастеринг трека"""
        
        # Загружаем аудио
        data, sr = librosa.load(io.BytesIO(audio), sr=self.sample_rate)
        
        # Многополосная компрессия
        data = await self._multiband_compression(data)
        
        # Финальный лимитер
        data = np.tanh(data * 0.8) / 0.8  # Soft clipping
        
        # Финальная нормализация
        data = await self._normalize_loudness(data, target_loudness=-12.0)
        
        # Конвертируем в байты
        output_buffer = io.BytesIO()
        sf.write(output_buffer, data, self.sample_rate, format='mp3', subtype='mp3')
        output_buffer.seek(0)
        
        return output_buffer.read()
    
    async def _multiband_compression(self, audio: np.ndarray) -> np.ndarray:
        """Многополосная компрессия"""
        
        # Разделяем на частотные диапазоны
        low = librosa.effects.preemphasis(audio, coef=-0.97)  # < 200 Hz
        mid = audio - low  # 200 Hz - 5 kHz
        
        # Компрессируем каждый диапазон отдельно
        low = await self._apply_compression(low, threshold=-25, ratio=2.5)
        mid = await self._apply_compression(mid, threshold=-20, ratio=3.0)
        
        # Объединяем обратно
        return low + mid
    
    def _get_pitch_correction(self, frequency: float) -> float:
        """Вычисляет коррекцию питча для автотюна"""
        
        # Таблица нот (A4 = 440 Hz)
        A4 = 440
        notes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        
        # Находим ближайшую ноту
        semitones_from_A4 = 12 * np.log2(frequency / A4)
        nearest_semitone = round(semitones_from_A4)
        
        # Вычисляем коррекцию
        correction = nearest_semitone - semitones_from_A4
        
        return correction