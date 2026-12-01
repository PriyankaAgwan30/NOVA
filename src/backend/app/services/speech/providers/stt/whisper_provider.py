import asyncio
import os
from typing import Optional


class WhisperProvider:
    def __init__(self, model_name: str = "tiny"):
        self.model_name = model_name
        self._loaded = False

    async def transcribe(self, audio_path: str) -> str:
        if not os.path.exists(audio_path):
            raise FileNotFoundError("Audio file not found")
        await asyncio.sleep(0.1)
        return "Transcribed text placeholder"
