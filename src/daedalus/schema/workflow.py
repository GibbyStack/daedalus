from enum import Enum

from pydantic import BaseModel, Field


class EdgeType(str, Enum):
    DIRECT = "direct"
    CONDITIONAL = "conditional"
    PARALLEL = "parallel"


class ConditionOperator(str, Enum):
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"
    CONTAINS = "contains"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"


class EdgeCondition(BaseModel):
    field: str = Field(..., description="Campo del estado a evaluar")
    operator: ConditionOperator = Field(..., description="Operador de comparación")
    value: str | None = Field(
        default=None,
        description="Valor a comparar (no requerido para is_null/is_not_null)",
    )


class Edge(BaseModel):
    model_config = {"populate_by_name": True}

    from_agent: str = Field(..., alias="from", description="Agente de origen")
    to_agent: str = Field(..., alias="to", description="Agente de destino")
    type: EdgeType = Field(default=EdgeType.DIRECT, description="Tipo de transición")
    condition: EdgeCondition | None = Field(
        default=None,
        description="Condición para transición condicional",
    )
    description: str | None = Field(
        default=None,
        description="Descripción de la regla de enrutamiento",
    )


class InterruptType(str, Enum):
    BEFORE_NODE = "before_node"
    AFTER_NODE = "after_node"


class Interrupt(BaseModel):
    agent_name: str = Field(..., description="Agente donde se configura la interrupción")
    interrupt_type: InterruptType = Field(
        ...,
        description="Momento de la interrupción: antes o después del nodo",
    )
    description: str | None = Field(
        default=None,
        description="Descripción de cuándo y por qué se pausa",
    )


class Workflow(BaseModel):
    entry_point: str | None = Field(
        default=None,
        description="Agente que recibe el primer mensaje del usuario",
    )
    edges: list[Edge] = Field(
        default_factory=list,
        description="Lista de aristas que definen el grafo",
    )
    interrupts: list[Interrupt] = Field(
        default_factory=list,
        description="Puntos de interrupción Human-in-the-Loop",
    )
    max_iterations: int = Field(
        default=10,
        ge=1,
        description="Máximo de iteraciones del loop del grafo (condición de seguridad)",
    )

    def add_edge(self, edge: Edge) -> None:
        self.edges.append(edge)

    def remove_edge(self, from_agent: str, to_agent: str) -> bool:
        for i, edge in enumerate(self.edges):
            if edge.from_agent == from_agent and edge.to_agent == to_agent:
                self.edges.pop(i)
                return True
        return False

    def get_edges_from(self, from_agent: str) -> list[Edge]:
        return [e for e in self.edges if e.from_agent == from_agent]

    def get_edges_to(self, to_agent: str) -> list[Edge]:
        return [e for e in self.edges if e.to_agent == to_agent]

    def add_interrupt(self, interrupt: Interrupt) -> None:
        self.interrupts.append(interrupt)

    def remove_interrupt(self, agent_name: str, interrupt_type: InterruptType) -> bool:
        for i, interrupt in enumerate(self.interrupts):
            if interrupt.agent_name == agent_name and interrupt.interrupt_type == interrupt_type:
                self.interrupts.pop(i)
                return True
        return False
