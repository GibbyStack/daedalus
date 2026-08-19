from enum import Enum

from pydantic import BaseModel, Field


class SessionPersistence(str, Enum):
    IN_MEMORY = "in_memory"
    POSTGRESQL = "postgresql"
    SQLITE = "sqlite"
    REDIS = "redis"
    FIRESTORE = "firestore"
    CLOUD_SQL = "cloud_sql"


class SessionConfig(BaseModel):
    persistence: SessionPersistence = Field(
        default=SessionPersistence.IN_MEMORY,
        description="Tipo de persistencia para las sesiones",
    )

    database_url: str | None = Field(
        default=None,
        description="URL de conexión a la base de datos (puede ser variable de entorno como $DATABASE_URL)",
    )
    table_name: str | None = Field(
        default="agent_sessions",
        description="Nombre de la tabla para almacenar sesiones",
    )
    database_dialect: str | None = Field(
        default="postgresql",
        description="Dialecto de la base de datos (postgresql, mysql, etc.)",
    )

    redis_url: str | None = Field(
        default=None,
        description="URL de conexión a Redis",
    )

    firestore_project: str | None = Field(
        default=None,
        description="Project ID de GCP para Firestore",
    )
