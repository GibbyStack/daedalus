from enum import Enum

from pydantic import BaseModel, Field


class ArtifactStorage(str, Enum):
    LOCAL = "local"
    GCS = "gcs"
    S3 = "s3"


class ArtifactType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    PDF = "pdf"
    AUDIO = "audio"
    VIDEO = "video"
    BINARY = "binary"


class ArtifactConfig(BaseModel):
    enabled: bool = Field(default=False, description="Habilitar manejo de artifacts")
    storage: ArtifactStorage = Field(
        default=ArtifactStorage.LOCAL,
        description="Backend de almacenamiento para artifacts",
    )
    max_file_size_mb: int = Field(
        default=10,
        description="Tamaño máximo de archivo en MB",
    )
    allowed_types: list[ArtifactType] = Field(
        default_factory=lambda: [ArtifactType.TEXT, ArtifactType.IMAGE, ArtifactType.PDF],
        description="Tipos de artifacts permitidos",
    )
    bucket_or_path: str | None = Field(
        default=None,
        description="Bucket de GCS/S3 o ruta local para artifacts",
    )
    versioning: bool = Field(
        default=True,
        description="Habilitar versionado de artifacts",
    )
