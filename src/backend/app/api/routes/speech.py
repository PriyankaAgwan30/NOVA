import asyncio
import tempfile

from functools import lru_cache
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
)

from fastapi.responses import Response

from app.schemas.speech import SynthesizeRequest
from app.services.speech.speech_service import SpeechService


router = APIRouter(tags=["Speech"])

MAX_AUDIO_SIZE = 10 * 1024 * 1024

speech_lock = asyncio.Lock()

ALLOWED_AUDIO_TYPES = {
    "audio/webm",
    "audio/wav",
    "audio/x-wav",
    "audio/ogg",
    "audio/mp4",
    "audio/mpeg",
}


@lru_cache(maxsize=1)
def get_speech_service() -> SpeechService:
    return SpeechService()


@router.post("/speech/transcribe")
async def transcribe(
    audio: UploadFile = File(...),
    service: SpeechService = Depends(get_speech_service),
):

    try:
        media_type = (audio.content_type or "").split(";")[0]

        if media_type not in ALLOWED_AUDIO_TYPES:
            raise HTTPException(
                status_code=415,
                detail="Unsupported audio format.",
            )

        async with speech_lock:

            with tempfile.TemporaryDirectory(
                prefix="nova_audio_"
            ) as directory:

                audio_path = Path(directory) / "recording"

                total = 0

                with audio_path.open("xb") as handle:

                    while True:
                        chunk = await audio.read(1024 * 1024)

                        if not chunk:
                            break

                        total += len(chunk)

                        if total > MAX_AUDIO_SIZE:
                            raise HTTPException(
                                status_code=413,
                                detail="Audio exceeds 10 MB.",
                            )

                        handle.write(chunk)

                if total == 0:
                    raise HTTPException(
                        status_code=400,
                        detail="Empty audio recording.",
                    )

                transcript = await service.transcribe(
                    str(audio_path)
                )

                if not transcript:
                    raise HTTPException(
                        status_code=422,
                        detail="No speech detected.",
                    )

                return {
                    "success": True,
                    "text": transcript,
                }

    except HTTPException:
        raise

    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Local speech resources are missing.",
        )

    except asyncio.TimeoutError:
        raise HTTPException(
            status_code=504,
            detail="Speech recognition timed out.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Local speech recognition failed.",
        )

    finally:
        await audio.close()


@router.post("/speech/synthesize")
async def synthesize(
    request: SynthesizeRequest,
    service: SpeechService = Depends(get_speech_service),
):

    try:
        async with speech_lock:
            audio = await service.synthesize(request.text)

        return Response(
            content=audio,
            media_type="audio/wav",
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid speech text.",
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Local voice resources are missing.",
        )

    except asyncio.TimeoutError:
        raise HTTPException(
            status_code=504,
            detail="Speech generation timed out.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Local speech generation failed.",
        )
