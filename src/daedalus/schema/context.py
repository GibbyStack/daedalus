from pydantic import BaseModel, Field


class ContextConfig(BaseModel):
    compress_enabled: bool = Field(
        default=True,
        description="Habilitar compresión automática de contexto (EventsCompactionConfig)",
    )
    token_threshold: int | None = Field(
        default=80000,
        gt=0,
        description=(
            "Trigger post-invocación: compacta cuando los tokens del prompt "
            "superan este umbral (par con event_retention_size)"
        ),
    )
    event_retention_size: int | None = Field(
        default=20,
        ge=0,
        description="Eventos crudos recientes que se conservan sin compactar (par con token_threshold)",
    )
    compaction_interval: int | None = Field(
        default=None,
        gt=0,
        description="Trigger sliding-window: N invocaciones nuevas disparan una compactación (par con overlap_size)",
    )
    overlap_size: int | None = Field(
        default=None,
        ge=0,
        description="Invocaciones previas incluidas al final del rango compactado (par con compaction_interval)",
    )
    summarizer_enabled: bool = Field(
        default=True,
        description=(
            "Emitir un LlmEventSummarizer explícito (necesario con root "
            "Workflow, que no tiene canonical_model)"
        ),
    )
    cache_enabled: bool = Field(
        default=False,
        description="Habilitar cache de contexto del modelo (solo Gemini)",
    )
    cache_ttl_minutes: int = Field(
        default=60,
        description="TTL del cache de contexto en minutos",
    )

    def has_token_trigger(self) -> bool:
        return self.token_threshold is not None and self.event_retention_size is not None

    def has_sliding_trigger(self) -> bool:
        return self.compaction_interval is not None and self.overlap_size is not None
