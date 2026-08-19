from enum import Enum

from pydantic import BaseModel, Field


class MemoryType(str, Enum):
    SHORT_TERM = "short_term"
    LONG_TERM = "long_term"
    HYBRID = "hybrid"


class VectorDBProvider(str, Enum):
    PGVECTOR = "pgvector"
    PINECONE = "pinecone"
    CHROMADB = "chromadb"
    VERTEX_AI = "vertex_ai"


class Memory(BaseModel):
    name: str = Field(..., description="Nombre único de la memoria")
    type: MemoryType = Field(..., description="Tipo de memoria")
    description: str | None = Field(default=None, description="Descripción de la memoria")

    max_messages: int | None = Field(
        default=None,
        description="Límite de mensajes para memoria a corto plazo (sliding window)",
    )

    vector_db: VectorDBProvider | None = Field(
        default=None,
        description="Proveedor de Vector DB para memoria a largo plazo",
    )
    connection_url: str | None = Field(
        default=None,
        description="URL de conexión o variable de entorno (ej. $PG_VECTOR_URI)",
    )
    table_name: str | None = Field(
        default=None,
        description="Nombre de la tabla o índice en la Vector DB",
    )
