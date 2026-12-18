import os
import shutil
import tempfile
from pathlib import Path

from app.core.config import settings
from app.services.speech.process_runner import run_local_process


class WhisperProvider:

    def __init__(self, model_name: str = "small"):
        self.model_name = model_name

        if model_name not in {"tiny", "base", "small", "medium"}:
            raise ValueError("Unsupported Whisper model.")

        self.model_path = (
            settings.embedding_models_dir
            / "whisper"
            / f"ggml-{model_name}.bin"
        )

    async def transcribe(self, audio_path: str) -> str:

        source = Path(audio_path)

        if not source.is_file():
            raise FileNotFoundError("Audio file not found.")

        if not self.model_path.is_file():
            raise FileNotFoundError(
                "Local Whisper model is missing."
            )

        if os.environ.get("NOVA_PACKAGED_MODE") == "1":
            configured = os.environ.get(
                "NOVA_SPEECH_BIN_DIR"
            )

            if not configured:
                raise RuntimeError(
                    "Bundled speech directory is missing."
                )

            directory = Path(configured)

            ffmpeg = str(directory / "ffmpeg")
            whisper = str(directory / "whisper-cli")

            for executable in (ffmpeg, whisper):
                if (
                    not Path(executable).is_file()
                    or not os.access(executable, os.X_OK)
                ):
                    raise RuntimeError(
                        "Bundled speech executable is missing."
                    )
        else:
            ffmpeg = shutil.which("ffmpeg")
            whisper = shutil.which("whisper-cli")

        if not ffmpeg or not whisper:
            raise RuntimeError(
                "Local speech recognition tools are missing."
            )

        with tempfile.TemporaryDirectory(
            prefix="nova_stt_"
        ) as directory:

            work_dir = Path(directory)
            wav_path = work_dir / "input.wav"
            output_path = work_dir / "transcript"

            await run_local_process(
                ffmpeg,
                "-nostdin",
                "-hide_banner",
                "-loglevel", "error",
                "-protocol_whitelist", "file,pipe",
                "-i", str(source),
                "-map", "0:a:0",
                "-vn",
                "-t", "60",
                "-ar", "16000",
                "-ac", "1",
                "-c:a", "pcm_s16le",
                "-y",
                str(wav_path),
                timeout=30,
            )

            await run_local_process(
                whisper,
                "-m", str(self.model_path),
                "-f", str(wav_path),
                "-l", "auto",
                "-t", "4",
                "-nt",
                "-np",
                "-otxt",
                "-of", str(output_path),
                timeout=120,
            )

            transcript_file = output_path.with_suffix(".txt")

            if not transcript_file.is_file():
                raise RuntimeError(
                    "Whisper did not produce a transcript."
                )

            transcript = transcript_file.read_text(
                encoding="utf-8"
            ).strip()

            return transcript
