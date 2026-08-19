from enum import Enum

from pydantic import BaseModel, Field


class CodeExecLanguage(str, Enum):
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    BASH = "bash"


class CodeExecConfig(BaseModel):
    enabled: bool = Field(default=False, description="Habilitar ejecución de código por agentes")
    language: CodeExecLanguage = Field(
        default=CodeExecLanguage.PYTHON,
        description="Lenguaje permitido para code execution",
    )
    use_sandbox: bool = Field(
        default=True,
        description="Ejecutar en sandbox aislado (Docker)",
    )
    timeout_seconds: int = Field(
        default=30,
        description="Timeout máximo de ejecución en segundos",
    )
    allowed_imports: list[str] = Field(
        default_factory=list,
        description="Lista de imports permitidos (vacío = sin restricciones en sandbox)",
    )
    max_output_length: int = Field(
        default=4096,
        description="Longitud máxima del output capturado",
    )
