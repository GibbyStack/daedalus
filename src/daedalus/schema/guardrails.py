from enum import Enum

from pydantic import BaseModel, Field


class SafetyThreshold(str, Enum):
    BLOCK_NONE = "block_none"
    BLOCK_LOW = "block_low"
    BLOCK_MEDIUM = "block_medium"
    BLOCK_HIGH = "block_high"


class SafetyCategory(str, Enum):
    HARASSMENT = "harassment"
    HATE_SPEECH = "hate_speech"
    SEXUALLY_EXPLICIT = "sexually_explicit"
    DANGEROUS_CONTENT = "dangerous_content"
    PROMPT_INJECTION = "prompt_injection"


class SafetySetting(BaseModel):
    category: SafetyCategory = Field(..., description="Categoría de seguridad")
    threshold: SafetyThreshold = Field(
        default=SafetyThreshold.BLOCK_MEDIUM,
        description="Umbral de bloqueo",
    )


class GuardrailsConfig(BaseModel):
    enabled: bool = Field(default=False, description="Habilitar guardrails globales")
    safety_settings: list[SafetySetting] = Field(
        default_factory=list,
        description="Configuraciones de seguridad por categoría",
    )
    block_prompt_injection: bool = Field(
        default=False,
        description="Bloquear intentos de inyección de prompt",
    )
    max_input_length: int | None = Field(
        default=None,
        description="Longitud máxima del input del usuario",
    )
