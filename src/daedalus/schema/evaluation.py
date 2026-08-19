from enum import Enum

from pydantic import BaseModel, Field


class EvalCriterion(str, Enum):
    TOOL_TRAJECTORY_AVG = "tool_trajectory_avg_score"
    RESPONSE_MATCH = "response_match_score"
    FINAL_RESPONSE_MATCH_V2 = "final_response_match_v2"
    RUBRIC_RESPONSE_QUALITY = "rubric_based_final_response_quality_v1"
    RUBRIC_TOOL_USE_QUALITY = "rubric_based_tool_use_quality_v1"
    HALLUCINATIONS = "hallucinations_v1"
    SAFETY = "safety_v1"
    TASK_SUCCESS = "multi_turn_task_success_v1"
    TRAJECTORY_QUALITY = "multi_turn_trajectory_quality_v1"
    TOOL_USE_QUALITY = "multi_turn_tool_use_quality_v1"
    CUSTOM_METRIC = "custom_metric"


class EvalCriterionConfig(BaseModel):
    criterion: EvalCriterion = Field(..., description="Criterio de evaluación")
    threshold: float = Field(
        default=0.8,
        ge=0.0,
        le=1.0,
        description="Umbral mínimo para considerar aprobado",
    )


class EvaluationConfig(BaseModel):
    enabled: bool = Field(default=False, description="Habilitar evaluación automatizada")
    criteria: list[EvalCriterionConfig] = Field(
        default_factory=lambda: [
            EvalCriterionConfig(criterion=EvalCriterion.TOOL_TRAJECTORY_AVG, threshold=1.0),
            EvalCriterionConfig(criterion=EvalCriterion.RESPONSE_MATCH, threshold=0.8),
        ],
        description="Criterios de evaluación activos",
    )
    eval_dataset_path: str | None = Field(
        default=None,
        description="Ruta al archivo de dataset de evaluación (.evalset.json)",
    )
    conformance_enabled: bool = Field(
        default=False,
        description="Habilitar conformance testing",
    )
    conformance_tests_path: str | None = Field(
        default="./tests",
        description="Ruta a los tests de conformance",
    )
