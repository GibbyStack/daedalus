---
type: Reference
title: Mapa de documentación de Daedalus
description: "Índice del conocimiento del proyecto — conceptos del bundle OKF, referencias y tutoriales por capítulo, con el estado de cada fase."
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:31:19Z
sources:
  - id: bundle
    resource: context/
    author: team:daedalus
    last_modified: 2026-08-23
  - id: consolidated
    resource: /specs/consolidate-docs.md
    author: agent/pi
    last_modified: 2026-08-23
---

# Mapa de documentación de Daedalus

Desde 2026-08-23 toda la documentación vive en el bundle OKF `context/`
(la carpeta `docs/` fue consolidada aquí y eliminada)[^consolidated].

## Índice del bundle

| Concepto | Contenido | Estado |
|---|---|---|
| [Daedalus — visión general](/concepts/daedalus-overview.md) | Qué es Daedalus, principio JSON-only, fases 1-5, stack | stable ✓ |
| [Jerarquía WS → Project → App](/concepts/hierarchy-workspace-project-app.md) | Workspace, project, app y responsabilidades | stable ✓ |
| [Schemas](/concepts/schemas.md) | 23 módulos Pydantic del lenguaje | stable ✓ |
| [Serialización](/concepts/serialization.md) | loader/validator JSON | stable ✓ |
| [CLI core (28 comandos)](/concepts/cli-core.md) | Grupos de comandos resumen | stable ✓ |
| [Compilador MCP](/concepts/mcp-compiler.md) | OpenAPI → FastMCP → Docker | stable ✓ |
| [Compilador ADK](/concepts/adk-compiler.md) | Features cap1-8 + gotchas ADK | stable ✓ |
| [Referencia de comandos CLI](/concepts/references/cli-commands.md) | Sintaxis `daedalus [-p] [-a]` + ejemplos por grupo | stable ✓ |
| [Estado runtime del proyecto finanzas](/concepts/references/runtime-state.md) | Apps, stack, pendientes (cap9 RAG, context reset, re-validar demos cap4-6) | stable ✓ |
| [Guía DX y cookbook ADK](/concepts/references/dx-cookbook.md) | 12 capítulos DX + patrones multi-agente ADK | stable ✓ |
| [Tutoriales cap1-8](/concepts/references/tutorials/cap1.md) | Guías paso a paso validadas en runtime (cap1-8) | stable ✓ |
| [Plan de tutoriales](/concepts/references/tutorials/plan.md) | Plan de 12 capítulos con comandos | stable ✓ |

## Tutoriales (capítulos)

| Cap | Apps | Patrón principal | Features nuevas | Cómo |
|---|---|---|---|---|
| 1 | — | — | Workspace, proyecto, modelo, tools MCP | [cap1](/concepts/references/tutorials/cap1.md) |
| 2 | `finanzas-assistant` | Single Agent | App, agente worker, MCP attach | [cap2](/concepts/references/tutorials/cap2.md) |
| 3 | `finanzas-assistant` | Router + Delegator | State, coordinator, conditional edges | [cap3](/concepts/references/tutorials/cap3.md) |
| 4 | `finanzas-chain` | Chain / Pipeline | Pipeline secuencial A→B→C | [cap4](/concepts/references/tutorials/cap4.md) |
| 5 | `finanzas-scatter` | Scatter-Gather | Fan-out paralelo, state list+append | [cap5](/concepts/references/tutorials/cap5.md) |
| 6 | `finanzas-supervisor` | Stateful Loop | Loop iterativo, 4 planning strategies | [cap6](/concepts/references/tutorials/cap6.md) |
| 7 | `finanzas-assistant` | Agent-as-a-Tool | Skills, sub-agentes, agents edit | [cap7](/concepts/references/tutorials/cap7.md) |
| 8 | `finanzas-assistant` | — | 6 session backends, context compress/cache | [cap8](/concepts/references/tutorials/cap8.md) |
| 9 | Todas | — | 3 memory types × 4 Vector DBs | pendiente |
| 10 | `finanzas-assistant` | — | 7 callbacks, guardrails, HITL interrupts | pendiente |
| 11 | `finanzas-assistant` | — | Streaming, grounding, code exec, eval, trace, artifacts | pendiente |
| 12 | `finanzas-assistant` + `finanzas-consumer` | A2A Network | A2A expose/consume, deploy targets, CRUD cleanup | pendiente |

## Estado del proyecto (a 2026-08-23)

- **Fases**: 1 ✓ · 2 ✓ · 3 ✓ · 4 en curso (cap1-8 validados en runtime) · 5 pendiente.
- **Proyecto demo**: `finanzas` con apps `finanzas-assistant/-chain/-scatter/-supervisor/-agenttool/-subagent`.
- **Stack demo**: Python 3.12, ADK 2.6.2 (+mcp), Deepseek vía LiteLLM, FastMCP + httpx, Docker.
- **Next**: capítulo 9 — memoria/RAG (ver [adk-compiler](/concepts/adk-compiler.md) "no soportado").

[^consolidated]: Espec de consolidación — /specs/consolidate-docs.md.
[^bundle]: context/ — bundle OKF, memoria principal del proyecto.