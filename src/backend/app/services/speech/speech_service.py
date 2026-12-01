import os
import tempfile
from typing import Optional

from app.core.config import settings
from app.services.llm.llm_service import LLMService
from app.services.speech.providers.stt.whisper_provider import WhisperProvider
from app.services.speech.providers.tts.piper_provider import PiperProvider


class SpeechService:
    def __init__(self):
        self.stt_provider = WhisperProvider(model_name=settings.whisper_model)
        self.tts_provider = PiperProvider(voice_name=settings.piper_voice, speech_rate=settings.speech_rate, speech_volume=settings.speech_volume)
        self.llm_service = LLMService()

    async def transcribe(self, audio_path: Optional[str] = None) -> str:
        if not audio_path:
            return ""
        return await self.stt_provider.transcribe(audio_path)

    async def synthesize(self, text: str) -> bytes:
        return await self.tts_provider.synthesize(text)

    async def voice_chat(self, audio_path: str) -> dict:
        transcript = await self.transcribe(audio_path)
        response_text = await self.llm_service.generate_response(transcript or "Hello")
        audio_bytes = await self.synthesize(response_text)

        temp_dir = tempfile.mkdtemp(prefix="nova_voice_", dir="/tmp")
        audio_path_out = os.path.join(temp_dir, "response.wav")
        with open(audio_path_out, "wb") as handle:
            handle.write(audio_bytes)

        return {
            "transcript": transcript,
            "response": response_text,
            "audio": audio_path_out,
        }
