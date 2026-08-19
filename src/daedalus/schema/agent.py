from enum import Enum

from pydantic import BaseModel, Field


class AgentRole(str, Enum):
    WORKER = "worker"
    COORDINATOR = "coordinator"


class Agent(BaseModel):
    name: str = Field(..., description="Nombre único del agente")
    role: AgentRole = Field(..., description="Rol: Worker (ejecuta tareas) o Coordinator (orquesta y delega)")
    model: str = Field(
        default="gemini-1.5-flash",
        description="Modelo fundacional asignado al agente",
    )
    model_preset: str | None = Field(
        default=None,
        description="Nombre del preset de modelo a usar (definido en model_presets)",
    )
    system_prompt: str = Field(..., description="System prompt que define el comportamiento del agente")
    tools: list[str] = Field(
        default_factory=list,
        description="Nombres de los tool sets vinculados a este agente",
    )
    memories: list[str] = Field(
        default_factory=list,
        description="Nombres de las memorias vinculadas a este agente",
    )
    skills: list[str] = Field(
        default_factory=list,
        description="Nombres de los skills vinculados a este agente",
    )
    sub_agents: list[str] = Field(
        default_factory=list,
        description="Nombres de otros agentes que este agente puede invocar como herramientas",
    )
    agent_tools: list[str] = Field(
        default_factory=list,
        description="Nombres de otros agentes expuestos como tools (AgentTool) — sin transferencia",
    )
    description: str | None = Field(
        default=None,
        description="Descripción legible del propósito del agente",
    )

    def add_tool(self, name: str) -> bool:
        if name not in self.tools:
            self.tools.append(name)
            return True
        return False

    def remove_tool(self, name: str) -> bool:
        if name in self.tools:
            self.tools.remove(name)
            return True
        return False

    def add_memory(self, name: str) -> bool:
        if name not in self.memories:
            self.memories.append(name)
            return True
        return False

    def remove_memory(self, name: str) -> bool:
        if name in self.memories:
            self.memories.remove(name)
            return True
        return False

    def add_skill(self, name: str) -> bool:
        if name not in self.skills:
            self.skills.append(name)
            return True
        return False

    def remove_skill(self, name: str) -> bool:
        if name in self.skills:
            self.skills.remove(name)
            return True
        return False

    def add_sub_agent(self, name: str) -> bool:
        if name not in self.sub_agents:
            self.sub_agents.append(name)
            return True
        return False

    def remove_sub_agent(self, name: str) -> bool:
        if name in self.sub_agents:
            self.sub_agents.remove(name)
            return True
        return False

    def add_agent_tool(self, name: str) -> bool:
        if name not in self.agent_tools:
            self.agent_tools.append(name)
            return True
        return False

    def remove_agent_tool(self, name: str) -> bool:
        if name in self.agent_tools:
            self.agent_tools.remove(name)
            return True
        return False
