from enum import Enum

from pydantic import BaseModel, Field


class DeployTarget(str, Enum):
    CLOUD_RUN = "cloud_run"
    GKE = "gke"
    AGENT_RUNTIME = "agent_runtime"
    DOCKER_COMPOSE = "docker_compose"
    CUSTOM = "custom"


class DeployConfig(BaseModel):
    target: DeployTarget = Field(
        default=DeployTarget.CLOUD_RUN,
        description="Plataforma de deployment",
    )
    project_id: str | None = Field(
        default=None,
        description="ID del proyecto GCP (para Cloud Run/GKE/Agent Runtime)",
    )
    region: str = Field(
        default="us-central1",
        description="Región de deployment",
    )
    service_name: str = Field(
        default="daedalus-agent",
        description="Nombre del servicio desplegado",
    )
    memory: str = Field(
        default="512Mi",
        description="Memoria asignada al servicio",
    )
    cpu: str = Field(
        default="1",
        description="CPU asignada al servicio",
    )
    min_instances: int = Field(default=0, description="Mínimo de instancias")
    max_instances: int = Field(default=10, description="Máximo de instancias")
    env_vars: dict[str, str] = Field(
        default_factory=dict,
        description="Variables de entorno para el deployment",
    )
