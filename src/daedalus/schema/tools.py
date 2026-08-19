from enum import Enum

from pydantic import BaseModel, Field


class ToolSource(str, Enum):
    OPENAPI = "openapi"
    MCP = "mcp"
    LOCAL = "local"


class MCPMode(str, Enum):
    """Modo de empaquetado del servidor MCP."""
    DOCKER = "docker"
    LOCAL = "local"


class EndpointSelection(BaseModel):
    method: str = Field(..., description="Método HTTP (GET, POST, PUT, DELETE)")
    path: str = Field(..., description="Ruta del endpoint")
    operation_id: str | None = Field(default=None, description="Operation ID del endpoint")
    selected: bool = Field(default=True, description="Si el endpoint fue seleccionado para empaquetar")


class ToolSet(BaseModel):
    name: str = Field(..., description="Nombre del paquete de herramientas")
    source: ToolSource = Field(..., description="Origen de las herramientas")
    source_path: str | None = Field(
        default=None,
        description="Ruta al archivo OpenAPI/Swagger de origen",
    )
    mode: MCPMode = Field(default=MCPMode.DOCKER, description="Modo de despliegue MCP")

    endpoints: list[EndpointSelection] = Field(
        default_factory=list,
        description="Endpoints seleccionados del archivo OpenAPI",
    )

    docker_port: int | None = Field(
        default=None,
        description="Puerto para el servidor MCP dockerizado",
    )
    target_api_url: str | None = Field(
        default=None,
        description="URL base de la API destino (puede ser variable de entorno)",
    )

    # Para Agent-as-a-Tool: un agente empaquetado como tool
    source_agent: str | None = Field(
        default=None,
        description="Nombre del agente exportado como herramienta (Agent-as-a-Tool)",
    )
    tool_description: str | None = Field(
        default=None,
        description="Descripción de cuándo usar esta tool (docstring para el LLM)",
    )

    def is_agent_tool(self) -> bool:
        return self.source_agent is not None
