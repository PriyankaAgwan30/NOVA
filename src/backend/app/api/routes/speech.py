from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse

from app.schemas.speech import SynthesizeRequest, TranscribeRequest, VoiceChatResponse
from app.services.speech.speech_service import SpeechService

router = APIRouter()


def get_speech_service() -> SpeechService:
    return SpeechService()


@router.post("/speech/transcribe")
async def transcribe(audio: UploadFile = File(...), service: SpeechService = Depends(get_speech_service)):
    temp_path = f"/tmp/{audio.filename}"
    with open(temp_path, "wb") as handle:
        handle.write(await audio.read())
    transcript = await service.transcribe(temp_path)
    return {"text": transcript}


@router.post("/speech/synthesize")
async def synthesize(request: SynthesizeRequest, service: SpeechService = Depends(get_speech_service)):
    audio_bytes = await service.synthesize(request.text)
    temp_path = "/tmp/nova_speech.wav"
    with open(temp_path, "wb") as handle:
        handle.write(audio_bytes)
    return FileResponse(temp_path, media_type="audio/wav")


@router.post("/chat/voice", response_model=VoiceChatResponse)
async def voice_chat(audio: UploadFile = File(...), service: SpeechService = Depends(get_speech_service)):
    temp_path = f"/tmp/{audio.filename}"
    with open(temp_path, "wb") as handle:
        handle.write(await audio.read())
    result = await service.voice_chat(temp_path)
    return VoiceChatResponse(**result)
