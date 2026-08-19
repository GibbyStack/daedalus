from enum import Enum

from pydantic import BaseModel, Field

from daedalus.schema.a2a import A2AConfig
from daedalus.schema.agent import Agent
from daedalus.schema.artifacts import ArtifactConfig
from daedalus.schema.callbacks import Callback
from daedalus.schema.code_exec import CodeExecConfig
from daedalus.schema.context import ContextConfig
from daedalus.schema.evaluation import EvaluationConfig
from daedalus.schema.grounding import GroundingConfig
from daedalus.schema.planning import PlanningConfig
from daedalus.schema.session import SessionConfig
from daedalus.schema.state import GraphState
from daedalus.schema.streaming import StreamingConfig
from daedalus.schema.workflow import Workflow


class TargetFramework(str, Enum):
    GOOGLE_ADK = "google-adk"


class DaedalusApp(BaseModel):
    name: str = Field(..., description="Nombre único de la app dentro del proyecto")
    description: str | None = Field(default=None, description="Descripción de la app")
    target: TargetFramework = Field(
        default=TargetFramework.GOOGLE_ADK,
        description="Framework de compilación destino",
    )

    state: GraphState = Field(
        default_factory=GraphState,
        description="Estado global del workflow (graph state)",
    )
    agents: list[Agent] = Field(
        default_factory=list,
        description="Agentes que componen la arquitectura de esta app",
    )
    workflow: Workflow = Field(
        default_factory=Workflow,
        description="Definición del grafo y flujo de trabajo",
    )
    session: SessionConfig = Field(
        default_factory=SessionConfig,
        description="Configuración de persistencia de sesiones para esta app",
    )
    context: ContextConfig | None = Field(
        default=None,
        description="Configuración de compresión y cache de contexto para esta app (opt-in)",
    )

    artifacts: ArtifactConfig | None = Field(
        default=None,
        description="Configuración de manejo de artifacts para esta app",
    )
    callbacks: list[Callback] = Field(
        default_factory=list,
        description="Callbacks y hooks del ciclo de vida para esta app",
    )
    skills: list[str] = Field(
        default_factory=list,
        description="Nombres de skills del proyecto linkeados a esta app",
    )
    global_instruction: str | None = Field(
        default=None,
        description="Instrucción global inyectada en todos los agentes de la app",
    )
    code_exec: CodeExecConfig | None = Field(
        default=None,
        description="Configuración de ejecución de código para esta app",
    )
    planning: PlanningConfig | None = Field(
        default=None,
        description="Configuración de planificación para esta app",
    )
    a2a: A2AConfig | None = Field(
        default=None,
        description="Configuración de A2A Protocol para esta app",
    )
    streaming: StreamingConfig | None = Field(
        default=None,
        description="Configuración de streaming para esta app",
    )
    evaluation: EvaluationConfig | None = Field(
        default=None,
        description="Configuración de evaluación automatizada para esta app",
    )
    grounding: GroundingConfig | None = Field(
        default=None,
        description="Configuración de grounding para esta app",
    )

    def get_agent(self, name: str) -> Agent | None:
        for agent in self.agents:
            if agent.name == name:
                return agent
        return None

    def add_agent(self, agent: Agent) -> None:
        if self.get_agent(agent.name):
            raise ValueError(f"El agente '{agent.name}' ya existe en esta app")
        self.agents.append(agent)

    def remove_agent(self, name: str) -> bool:
        agent = self.get_agent(name)
        if agent:
            self.agents.remove(agent)
            return True
        return False

    def get_callback(self, name: str) -> Callback | None:
        for cb in self.callbacks:
            if cb.name == name:
                return cb
        return None

    def add_callback(self, callback: Callback) -> None:
        if self.get_callback(callback.name):
            raise ValueError(f"El callback '{callback.name}' ya existe en esta app")
        self.callbacks.append(callback)

    def remove_callback(self, name: str) -> bool:
        callback = self.get_callback(name)
        if callback:
            self.callbacks.remove(callback)
            return True
        return False

    def get_skill(self, name: str) -> str | None:
        return name if name in self.skills else None

    def link_skill(self, name: str) -> None:
        if name not in self.skills:
            self.skills.append(name)

    def unlink_skill(self, name: str) -> bool:
        if name in self.skills:
            self.skills.remove(name)
            return True
        return False
