
from pydantic import BaseModel, Field

from daedalus.schema.deploy import DeployConfig
from daedalus.schema.guardrails import GuardrailsConfig
from daedalus.schema.memory import Memory
from daedalus.schema.model import ModelPreset
from daedalus.schema.skill import Skill
from daedalus.schema.tools import ToolSet
from daedalus.schema.trace import TraceConfig

SCHEMA_VERSION = "0.1.0"


class EnvironmentVariable(BaseModel):
    key: str = Field(..., description="Nombre de la variable de entorno")
    description: str | None = Field(default=None, description="Descripción de su uso")
    required: bool = Field(default=False, description="Si es requerida para el build")


class DaedalusProject(BaseModel):
    version: str = Field(
        default=SCHEMA_VERSION,
        description="Versión del schema de Daedalus",
    )
    name: str = Field(..., description="Nombre del proyecto")
    description: str | None = Field(default=None, description="Descripción del proyecto")

    apps: list[str] = Field(
        default_factory=list,
        description="Nombres de las apps definidas en este proyecto (archivos en .daedalus/apps/)",
    )

    environment: list[EnvironmentVariable] = Field(
        default_factory=list,
        description="Variables de entorno compartidas por todas las apps del proyecto",
    )

    model_presets: list[ModelPreset] = Field(
        default_factory=list,
        description="Presets de modelos LLM reutilizables por las apps",
    )
    tool_sets: list[ToolSet] = Field(
        default_factory=list,
        description="Conjuntos de herramientas compartidas (MCP, OpenAPI)",
    )
    memories: list[Memory] = Field(
        default_factory=list,
        description="Memorias compartidas (short-term, long-term, hybrid)",
    )
    skills: list[Skill] = Field(
        default_factory=list,
        description="Skills Agent Skills (ADK) compartidos — contenido en <proyecto>/skills/<name>/",
    )

    guardrails: GuardrailsConfig | None = Field(
        default=None,
        description="Configuración de guardrails y seguridad compartida",
    )
    trace: TraceConfig = Field(
        default_factory=TraceConfig,
        description="Configuración de observabilidad y tracing",
    )
    deploy: DeployConfig | None = Field(
        default=None,
        description="Configuración de deployment por defecto",
    )

    def add_app(self, name: str) -> None:
        if name in self.apps:
            raise ValueError(f"La app '{name}' ya existe en el proyecto")
        self.apps.append(name)

    def remove_app(self, name: str) -> bool:
        if name in self.apps:
            self.apps.remove(name)
            return True
        return False

    def get_model_preset(self, name: str) -> ModelPreset | None:
        for mp in self.model_presets:
            if mp.name == name:
                return mp
        return None

    def get_tool_set(self, name: str) -> ToolSet | None:
        for ts in self.tool_sets:
            if ts.name == name:
                return ts
        return None

    def get_memory(self, name: str) -> Memory | None:
        for memory in self.memories:
            if memory.name == name:
                return memory
        return None

    def add_env_var(self, env_var: EnvironmentVariable) -> None:
        if any(e.key == env_var.key for e in self.environment):
            raise ValueError(f"La variable de entorno '{env_var.key}' ya existe en el proyecto")
        self.environment.append(env_var)

    def remove_env_var(self, key: str) -> bool:
        for i, e in enumerate(self.environment):
            if e.key == key:
                self.environment.pop(i)
                return True
        return False

    def get_env_var(self, key: str) -> EnvironmentVariable | None:
        for e in self.environment:
            if e.key == key:
                return e
        return None

    def add_model_preset(self, preset: ModelPreset) -> None:
        if self.get_model_preset(preset.name):
            raise ValueError(f"El preset '{preset.name}' ya existe en el proyecto")
        self.model_presets.append(preset)

    def remove_model_preset(self, name: str) -> bool:
        preset = self.get_model_preset(name)
        if preset:
            self.model_presets.remove(preset)
            return True
        return False

    def add_tool_set(self, tool_set: ToolSet) -> None:
        if self.get_tool_set(tool_set.name):
            raise ValueError(f"El tool set '{tool_set.name}' ya existe en el proyecto")
        self.tool_sets.append(tool_set)

    def remove_tool_set(self, name: str) -> bool:
        ts = self.get_tool_set(name)
        if ts:
            self.tool_sets.remove(ts)
            return True
        return False

    def add_memory_def(self, memory: Memory) -> None:
        if self.get_memory(memory.name):
            raise ValueError(f"La memoria '{memory.name}' ya existe en el proyecto")
        self.memories.append(memory)

    def remove_memory_def(self, name: str) -> bool:
        mem = self.get_memory(name)
        if mem:
            self.memories.remove(mem)
            return True
        return False

    def get_skill(self, name: str) -> Skill | None:
        for skill in self.skills:
            if skill.name == name:
                return skill
        return None

    def add_skill_def(self, skill: Skill) -> None:
        if self.get_skill(skill.name):
            raise ValueError(f"El skill '{skill.name}' ya existe en el proyecto")
        self.skills.append(skill)

    def remove_skill_def(self, name: str) -> bool:
        skill = self.get_skill(name)
        if skill:
            self.skills.remove(skill)
            return True
        return False
