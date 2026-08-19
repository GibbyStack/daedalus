from enum import Enum

from pydantic import BaseModel, Field


class ModelProvider(str, Enum):
    GEMINI = "gemini"
    GEMINI_VERTEX = "gemini_vertex"
    CLAUDE = "claude"
    GPT = "gpt"
    DEEPSEEK = "deepseek"
    OLLAMA = "ollama"
    VLLM = "vllm"
    LITELLM = "litellm"


class ModelPreset(BaseModel):
    name: str = Field(..., description="Nombre del preset de modelo")
    provider: ModelProvider = Field(..., description="Proveedor del modelo")
    model: str = Field(..., description="Identificador del modelo (ej. gemini-1.5-pro)")

    temperature: float = Field(
        default=0.2,
        ge=0.0,
        le=2.0,
        description="Temperatura del modelo (0.0 = determinista, 2.0 = creativo)",
    )
    max_output_tokens: int = Field(
        default=1024,
        description="Máximo de tokens en la respuesta",
    )
    top_p: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Top-p sampling",
    )
    top_k: int | None = Field(
        default=None,
        description="Top-k sampling",
    )
    stop_sequences: list[str] | None = Field(
        default=None,
        description="Secuencias de parada",
    )
    safety_settings: dict | None = Field(
        default=None,
        description="Configuraciones de seguridad específicas del modelo",
    )
