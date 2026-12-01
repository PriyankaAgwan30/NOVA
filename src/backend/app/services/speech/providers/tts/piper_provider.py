import asyncio
import math
import struct
import wave
from io import BytesIO


class PiperProvider:
    def __init__(self, voice_name: str = "en_US-lessac-medium", speech_rate: float = 1.0, speech_volume: float = 1.0):
        self.voice_name = voice_name
        self.speech_rate = speech_rate
        self.speech_volume = speech_volume

    async def synthesize(self, text: str) -> bytes:
        await asyncio.sleep(0.1)
        sample_rate = 16000
        duration = min(1.0 + len(text) / 20.0, 2.0)
        frequency = 440.0
        amplitude = 12000
        frame_count = int(duration * sample_rate)

        buffer = BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            for index in range(frame_count):
                sample = int(amplitude * math.sin(2 * math.pi * frequency * index / sample_rate) * self.speech_volume)
                wav_file.writeframesraw(struct.pack("<h", sample))

        return buffer.getvalue()
