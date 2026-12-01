import asyncio
import wave

from fastapi.testclient import TestClient

from app.main import app
from app.services.speech.providers.tts.piper_provider import PiperProvider


def test_speech_transcribe_endpoint_returns_text_shape():
    client = TestClient(app)
    response = client.post(
        "/speech/transcribe",
        files={"audio": ("voice.wav", b"fake-audio", "audio/wav")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert "text" in payload


def test_piper_provider_generates_wav_bytes_for_speech():
    provider = PiperProvider()
    audio_bytes = asyncio.run(provider.synthesize("hello"))

    assert audio_bytes.startswith(b"RIFF")
    with wave.open("/tmp/test_speech.wav", "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(audio_bytes)
