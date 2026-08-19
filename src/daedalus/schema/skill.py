import re

from pydantic import BaseModel, Field, field_validator

_ADK_KEBAB_NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class Skill(BaseModel):
    """Skill en formato Agent Skills (ADK).

    El contenido vive en <proyecto>/skills/<name>/SKILL.md
    (frontmatter YAML + body Markdown, más references/assets/scripts opcionales).
    """

    name: str = Field(..., description="Nombre del skill en kebab-case")
    description: str = Field(..., description="Qué hace el skill y cuándo usarlo")
    instructions: str = Field(
        default="",
        description="Cuerpo de instrucciones del SKILL.md (Markdown)",
    )
    license: str | None = Field(default=None, description="Licencia (opcional)")
    allowed_tools: str | None = Field(
        default=None,
        description="Lista de tools pre-aprobadas separadas por espacio (opcional)",
    )

    @field_validator("name")
    @classmethod
    def _validate_name(cls, v: str) -> str:
        if len(v) > 64:
            raise ValueError("El nombre del skill debe tener máximo 64 caracteres.")
        if not _ADK_KEBAB_NAME_PATTERN.match(v):
            raise ValueError(
                f"El nombre del skill '{v}' debe ser kebab-case "
                "(solo minúsculas, números y guiones; sin guiones al inicio/final ni consecutivos)."
            )
        return v
