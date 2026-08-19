from enum import Enum

from pydantic import BaseModel, Field


class A2AMode(str, Enum):
    EXPOSE = "expose"
    CONSUME = "consume"


class A2AConfig(BaseModel):
    enabled: bool = Field(default=False, description="Habilitar A2A Protocol")
    mode: A2AMode = Field(..., description="Modo: exponer agente o consumir agente remoto")

    # Para modo expose
    agents_to_expose: list[str] = Field(
        default_factory=list,
        description="Nombres de los agentes a exponer vía A2A",
    )
    service_name: str | None = Field(
        default=None,
        description="Nombre del servicio A2A",
    )
    endpoint: str | None = Field(
        default=None,
        description="Endpoint donde se expone el agente A2A",
    )

    # Para modo consume
    remote_agent_url: str | None = Field(
        default=None,
        description="URL del agente remoto A2A a consumir",
    )
    remote_agent_name: str | None = Field(
        default=None,
        description="Nombre del agente remoto",
    )
