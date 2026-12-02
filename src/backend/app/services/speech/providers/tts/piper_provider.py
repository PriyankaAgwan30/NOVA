import sys
import tempfile
import re
from pathlib import Path

from app.core.config import settings
from app.services.speech.process_runner import run_local_process


class PiperProvider:

    def __init__(
        self,
        voice_name: str = "en_US-lessac-medium",
        speech_rate: float = 1.0,
        speech_volume: float = 1.0,
    ):

        if not re.fullmatch(r"[A-Za-z0-9_-]+", voice_name):
            raise ValueError("Invalid voice name.")

        self.voice_name = voice_name
        self.speech_rate = max(0.5, min(speech_rate, 2.0))
        self.speech_volume = max(0.0, min(speech_volume, 2.0))

        self.model_path = (
            settings.embedding_models_dir
            / "piper"
            / f"{voice_name}.onnx"
        )

        self.config_path = Path(
            str(self.model_path) + ".json"
        )

    async def synthesize(self, text: str) -> bytes:

        text = text.strip()

        if not text or len(text) > 8000:
            raise ValueError("Invalid speech text.")

        if not self.model_path.is_file():
            raise FileNotFoundError(
                "Local Piper voice is missing."
            )

        if not self.config_path.is_file():
            raise FileNotFoundError(
                "Piper voice configuration is missing."
            )

        with tempfile.TemporaryDirectory(
            prefix="nova_tts_"
        ) as directory:

            output_path = Path(directory) / "speech.wav"

            await run_local_process(
                sys.executable,
                "-m", "piper",
                "--model", str(self.model_path),
                "--config", str(self.config_path),
                "--output-file", str(output_path),
                "--length-scale", str(1.0 / self.speech_rate),
                "--volume", str(self.speech_volume),
                input_data=(text + "\n").encode("utf-8"),
                timeout=120,
            )

            if not output_path.is_file():
                raise RuntimeError(
                    "Piper did not generate audio."
                )

            audio = output_path.read_bytes()

            if not audio.startswith(b"RIFF"):
                raise RuntimeError("Invalid generated audio.")

            return audio
