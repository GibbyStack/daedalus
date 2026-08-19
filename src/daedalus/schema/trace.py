from enum import Enum

from pydantic import BaseModel, Field


class TraceBackend(str, Enum):
    GOOGLE_CLOUD_TRACE = "google_cloud_trace"
    LANGSMITH = "langsmith"
    CONSOLE = "console"
    NONE = "none"


class TraceConfig(BaseModel):
    backend: TraceBackend = Field(
        default=TraceBackend.CONSOLE,
        description="Backend de telemetría para tracing",
    )
    project_id: str | None = Field(
        default=None,
        description="ID del proyecto GCP (para Google Cloud Trace)",
    )
    api_key: str | None = Field(
        default=None,
        description="API key para el backend de tracing (ej. LangSmith)",
    )
    log_level: str = Field(
        default="INFO",
        description="Nivel de logging para traces",
    )
