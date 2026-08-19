from enum import Enum

from pydantic import BaseModel, Field


class StreamingMode(str, Enum):
    TEXT = "text"
    AUDIO = "audio"
    VIDEO = "video"
    BIDIRECTIONAL = "bidirectional"


class StreamingConfig(BaseModel):
    enabled: bool = Field(default=False, description="Habilitar streaming")
    mode: StreamingMode = Field(
        default=StreamingMode.TEXT,
        description="Modo de streaming",
    )
    voice_name: str = Field(
        default="Puck",
        description="Nombre de la voz para streaming de audio",
    )
    audio_format: str = Field(
        default="pcm16",
        description="Formato de audio (pcm16, mp3, etc.)",
    )
    enable_interruptions: bool = Field(
        default=True,
        description="Permitir interrupciones del usuario durante el streaming",
    )
