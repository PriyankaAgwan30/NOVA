import asyncio
import io
from unittest.mock import AsyncMock, patch
import wave

from fastapi.testclient import TestClient

from app.main import app
from app.services.speech.providers.tts.piper_provider import PiperProvider


def test_speech_transcribe_endpoint_returns_text_shape():
    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b"\x00\x00" * 16000)

    expected_text = "Nova offline speech test."

    with patch(
        "app.services.speech.providers.stt.whisper_provider."
        "WhisperProvider.transcribe",
        new_callable=AsyncMock,
    ) as transcribe:
        transcribe.return_value = expected_text

        client = TestClient(app)

        response = client.post(
            "/speech/transcribe",
            files={
                "audio": (
                    "voice.wav",
                    buffer.getvalue(),
                    "audio/wav",
                )
            },
        )

        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["text"] == expected_text

        transcribe.assert_awaited_once()


def test_piper_provider_generates_wav_bytes_for_speech():
    provider = PiperProvider()
    audio_bytes = asyncio.run(provider.synthesize("hello"))

    assert audio_bytes.startswith(b"RIFF")
    with wave.open("/tmp/test_speech.wav", "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(audio_bytes)
