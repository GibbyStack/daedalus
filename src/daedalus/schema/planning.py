from enum import Enum

from pydantic import BaseModel, Field


class PlanningStrategy(str, Enum):
    REACT = "react"
    PLAN_AND_EXECUTE = "plan_and_execute"
    BUILT_IN = "built_in"


class PlanningConfig(BaseModel):
    enabled: bool = Field(default=False, description="Habilitar planificación")
    strategy: PlanningStrategy = Field(
        default=PlanningStrategy.REACT,
        description="Estrategia de planificación",
    )
    max_steps: int = Field(
        default=10,
        description="Número máximo de pasos de planificación",
    )
    enable_reflection: bool = Field(
        default=False,
        description="Permitir que el agente reflexione sobre sus pasos previos",
    )
