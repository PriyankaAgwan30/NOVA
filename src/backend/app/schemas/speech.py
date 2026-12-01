from typing import Optional

from pydantic import BaseModel, Field


class TranscribeRequest(BaseModel):
    audio_path: Optional[str] = None


class SynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1)


class VoiceChatResponse(BaseModel):
    transcript: str
    response: str
    audio: str
