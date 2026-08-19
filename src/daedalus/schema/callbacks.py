from enum import Enum

from pydantic import BaseModel, Field


class CallbackPoint(str, Enum):
    BEFORE_MODEL = "before_model"
    AFTER_MODEL = "after_model"
    BEFORE_TOOL = "before_tool"
    AFTER_TOOL = "after_tool"
    BEFORE_AGENT = "before_agent"
    AFTER_AGENT = "after_agent"
    ON_ERROR = "on_error"


class Callback(BaseModel):
    name: str = Field(..., description="Nombre identificador del callback")
    point: CallbackPoint = Field(..., description="Punto de inyección en el ciclo de vida")
    agent_name: str | None = Field(
        default=None,
        description="Agente al que aplica el callback (None = global)",
    )
    tool_name: str | None = Field(
        default=None,
        description="Herramienta a la que aplica (None = todas)",
    )
    description: str | None = Field(
        default=None,
        description="Descripción de lo que hace el callback",
    )
    code: str | None = Field(
        default=None,
        description="Código inline del callback (se generará en el build)",
    )
    file_path: str | None = Field(
        default=None,
        description="Ruta a archivo externo con el código del callback",
    )
