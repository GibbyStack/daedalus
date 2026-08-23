---
type: Reference
title: Mapa de documentación de Daedalus
description: Índice de docs/PLAN.md, ROADMAP.md, start.md, context.md, dx-guide.md, command.md, cookbook.md y tutorials cap1-9, con el estado de cada fase y capítulo.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:26:06Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:31:19Z
sources:
  - id: docs
    resource: docs/
    author: human:carlos
    last_modified: 2026-08-23
  - id: ctx
    resource: docs/context.md
    author: human:carlos
    last_modified: 2026-08-21
---

# Mapa de documentación de Daedalus

## Raíz de docs/

| Archivo | Contenido | Estado |
|---|---|---|
| `PLAN.md` | Plan de implementación: arquitectura, 5 fases, comandos, escenarios 1–8 documentados (9–13 pendientes), stack | Actual (fase 4 en curso) |
| `ROADMAP.md` | Fases 2–5, pendientes transversales (CI/CD, PyPI, MkDocs), mejoras con IA | Actual |
| `start.md` | ¿Qué es Daedalus? fases a gran escala, escenarios A/B/C | Intro |
| `context.md` | **Contexto para retomar**: estado cap8, proyecto `finanzas`, stack técnico, features del compilador, gotchas runtime, estado cap7 y cap8 | Es el punto de entrada para retomar |
| `dx-guide.md` | Guía DX — 8 escenarios documentados y validados | Fase 2 |
| `command.md` | Referencia de comandos de la CLI | Ref |
| `cookbook.md` | Recetas / patrones de uso | Ref |

## Tutoriales (`docs/tutorials/`)

| Capítulo | Tema | Estado |
|---|---|---|
| `cap1` | Setup y primeros pasos | ✓ |
| `cap2` | Estructura y direccionamiento | ✓ runtime |
| `cap3` | Router condicional + MCP (finanzas-assistant) | ✓ runtime |
| `cap4` | Chain secuencial (finanzas-chain) | ✓ runtime |
| `cap5` | Fan-out paralelo + JoinNode (finanzas-scatter) | ✓ runtime |
| `cap6` | Loops condicionales + planning | ✓ runtime |
| `cap7` | Agent-as-a-Tool + Skills (3 demos validados; fixes single_turn/propagación) | ✓ runtime |
| `cap8` | Persistencia de sesiones + contexto (sqlite/postgres, compaction, cache) | ✓ runtime |
| `cap9` | **Memoria y RAG** | **Siguiente** |
| `plan.md` | Plan de capítulos | — |

## Estado del proyecto (a 2026-08-21)

- **Fases**: 1 ✓ · 2 ✓ · 3 ✓ · 4 en curso (cap1-8) · 5 pendiente.
- **Proyecto demo**: `finanzas` (`~/.daedalus`) con 5 apps: `finanzas-assistant`,
  `-chain`, `-scatter`, `-agenttool`, `-subagent`.
- **Stack demo**: Python 3.12, ADK 2.6.2 (+mcp), Deepseek vía LiteLLM 1.95,
  FastMCP + httpx, toolset `finanzas_mcp` (7 endpoints HermesAI, Docker puerto 8080).
- **Next**: capítulo 9 — memoria/RAG (ver [adk-compiler](/concepts/adk-compiler.md)
  "no soportado": memoria/RAG pendiente).

[^docs]: docs/ — documentación del proyecto.
[^ctx]: docs/context.md — estado del proyecto a retomar.