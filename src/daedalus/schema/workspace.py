from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field


class TargetFramework(str, Enum):
    GOOGLE_ADK = "google-adk"


class ProjectReference(BaseModel):
    name: str = Field(..., description="Nombre del proyecto")
    path: str = Field(..., description="Ruta absoluta al directorio del proyecto")


class WorkspaceDefaults(BaseModel):
    target: TargetFramework = Field(
        default=TargetFramework.GOOGLE_ADK,
        description="Framework de compilación por defecto",
    )


class DaedalusWorkspace(BaseModel):
    version: str = Field(default="0.1.0", description="Versión del schema del workspace")
    user: str = Field(default="default", description="Nombre del usuario")
    projects: list[ProjectReference] = Field(
        default_factory=list,
        description="Proyectos registrados en este workspace",
    )
    defaults: WorkspaceDefaults = Field(
        default_factory=WorkspaceDefaults,
        description="Configuraciones por defecto para nuevos proyectos",
    )

    def add_project(self, name: str, path: str | Path) -> ProjectReference:
        existing = self.get_project(name)
        if existing:
            raise ValueError(f"El proyecto '{name}' ya existe en el workspace")
        ref = ProjectReference(name=name, path=str(Path(path).resolve()))
        self.projects.append(ref)
        return ref

    def get_project(self, name: str) -> ProjectReference | None:
        for p in self.projects:
            if p.name == name:
                return p
        return None

    def remove_project(self, name: str) -> bool:
        project = self.get_project(name)
        if project:
            self.projects.remove(project)
            return True
        return False
