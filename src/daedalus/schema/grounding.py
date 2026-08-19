from pydantic import BaseModel, Field


class GroundingConfig(BaseModel):
    enabled: bool = Field(default=False, description="Habilitar grounding con Google Search")
    google_search_enabled: bool = Field(
        default=False,
        description="Usar Google Search como fuente de grounding",
    )
    dynamic_threshold: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Umbral de confianza para grounding dinámico",
    )
    enterprise_grounding: bool = Field(
        default=False,
        description="Usar grounding con datos empresariales privados (Vertex AI)",
    )
