---
type: Code Module
title: Schemas del lenguaje Daedalus
description: 23 módulos Pydantic v2 que definen el Daedalus Architecture Language (workspace, project, app, state, agent, workflow, memory, tools, session, model, …).
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:26:06Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:31:19Z
sources:
  - id: plan
    resource: /concepts/references/dx-cookbook.md
    author: human:carlos
    last_modified: 2026-08-23
  - id: init
    resource: src/daedalus/schema/__init__.py
    author: team:daedalus
    last_modified: 2026-08-19
  - id: tests
    resource: tests/
    author: team:daedalus
    last_modified: 2026-08-19
---

# Schemas del lenguaje Daedalus

Fase 1 (completada): el *Daedalus Architecture Language* vive en
`src/daedalus/schema/` — 23 módulos Pydantic v2 (más `serialization/`).
Cubre la jerarquía completa y cada feature de app[^plan]. 78 tests unitarios
de la Fase 1[^plan][^tests].

## Módulos principales

| Módulo | Modelos exportados | Rol |
|---|---|---|
| `workspace.py` | `DaedalusWorkspace`, `ProjectReference`, `TargetFramework`, `WorkspaceDefaults` | Raíz del usuario |
| `project.py` | `DaedalusProject`, `EnvironmentVariable`, `SCHEMA_VERSION` | Recursos compartidos |
| `app.py` | `DaedalusApp` | Arquitectura del agente (contiene todo lo demás) |
| `state.py` | `GraphState`, `StateField`, `StateFieldType`, `StateReducer` | Estado global tipado |
| `agent.py` | `Agent`, `AgentRole` | Coordinadores vs workers; `sub_agents`/`agent_tools` |
| `workflow.py` | `Workflow`, `Edge`, `EdgeCondition`, `EdgeType`, `ConditionOperator`, `Interrupt`, `InterruptType` | Grafo, routing condicional, HITL |
| `memory.py` | `Memory`, `MemoryType`, `VectorDBProvider` | Memoria/RAG (feature cap9) |
| `tools.py` | `ToolSet`, `ToolSource`, `MCPMode`, `EndpointSelection` | Imports OpenAPI → tool sets |
| `session.py` | `SessionConfig`, `SessionPersistence` | Backends de sesión |
| `model.py` | `ModelPreset`, `ModelProvider` | Presets de LLM (p. ej. `deepseek`) |
| `guardrails.py` | `GuardrailsConfig`, `SafetyCategory`, `SafetySetting`, `SafetyThreshold` | Seguridad |
| `trace.py` | `TraceConfig`, `TraceBackend` | Trazabilidad |
| `skill.py` | `Skill` | Skills en 3 niveles (proyecto→app→agente) |
| `callbacks.py` | `Callback`, `CallbackPoint` | Hooks |
| `artifacts.py` | `ArtifactConfig`, `ArtifactStorage`, `ArtifactType` | Artefactos compartidos |
| `code_exec.py` | `CodeExecConfig`, `CodeExecLanguage` | Ejecución de código |
| `planning.py` | `PlanningConfig`, `PlanningStrategy` | Estrategias (react, plan_and_execute, built_in) |
| `a2a.py` | `A2AConfig`, `A2AMode` | Protocolo A2A |
| `streaming.py` | `StreamingConfig`, `StreamingMode` | Streaming |
| `evaluation.py` | `EvaluationConfig`, `EvalCriterion`, `EvalCriterionConfig` | Evaluación con datasets |
| `grounding.py` | `GroundingConfig` | Grounding |
| `context.py` | `ContextConfig` | Compresión + cache (por app) |
| `deploy.py` | `DeployConfig`, `DeployTarget` | Despliegue |

## Reglas de diseño

- **Jerarquía estricta**: workspace → project → app; los recursos compartidos
  viven arriba (project), la arquitectura abajo (app)[^init].
- **Serialización con validación**: `serialization/` carga JSON → modelos y
  valida; `init_project`/`init_app` crean los archivos. Ver
  [serialization](/concepts/serialization.md).
- **Enums tipados** para todo lo acotado (p. ej. `AgentRole`, `EdgeType`,
  `ConditionOperator`, `SessionPersistence`) — el compilador los traduce a
  primitivas ADK[^init].

[^plan]: /concepts/references/dx-cookbook.md — Fase 1, 21+ schemas y tests.
[^init]: src/daedalus/schema/__init__.py — exports públicos del paquete.
[^tests]: tests/test_schema_*.py — suite unitaria por dominio.