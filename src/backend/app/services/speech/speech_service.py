from app.core.config import settings

from app.services.speech.providers.stt.whisper_provider import (
    WhisperProvider,
)

from app.services.speech.providers.tts.piper_provider import (
    PiperProvider,
)


class SpeechService:

    def __init__(self):

        self.stt_provider = WhisperProvider(
            model_name=settings.whisper_model
        )

        self.tts_provider = PiperProvider(
            voice_name=settings.piper_voice,
            speech_rate=settings.speech_rate,
            speech_volume=settings.speech_volume,
        )

    async def transcribe(self, audio_path: str) -> str:
        return await self.stt_provider.transcribe(audio_path)

    async def synthesize(self, text: str) -> bytes:
        return await self.tts_provider.synthesize(text)
