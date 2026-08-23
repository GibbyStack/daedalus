---
type: Spec
title: Bundle OKF de onboarding — Daedalus
description: Estructura del bundle context/ que documenta el conocimiento del proyecto Daedalus (AaC) para futuras sesiones.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:26:06Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:31:19Z
sources:
  - id: plan
    resource: docs/PLAN.md
    author: human:carlos
    last_modified: 2026-08-23
  - id: roadmap
    resource: docs/ROADMAP.md
    author: human:carlos
    last_modified: 2026-08-23
  - id: context
    resource: docs/context.md
    author: human:carlos
    last_modified: 2026-08-21
  - id: start
    resource: docs/start.md
    author: human:carlos
    last_modified: 2026-08-21
---

# Spec: Bundle OKF de onboarding — Daedalus

> Nota (2026-08-23): las fuentes `docs/*` de este spec fueron consolidadas en los
> [references del bundle](/concepts/references/docs-map.md) y la carpeta `docs/`
> eliminada — ver [consolidate-docs](/specs/consolidate-docs.md).

## Objetivo

Documentar el conocimiento esencial del proyecto **Daedalus**
(Agent-Infrastructure-as-Code, AaC) en el bundle OKF `context/`, para que
cualquier sesión futura pueda retomar el trabajo sin re-leer toda la
documentación. Es la tarea de "inicializar el contexto del proyecto".

## Alcance

Crear/actualizar 8 conceptos OKF en el bundle (más este spec):

| Concepto | Type | Contenido clave |
|---|---|---|
| `/concepts/daedalus-overview.md` | Domain Concept | Qué es Daedalus, principio JSON-only, fases 1-5, stack (Python 3.10+, uv, Pydantic v2, Click/Rich/Questionary, Google ADK 2.6.2, FastMCP) |
| `/concepts/hierarchy-workspace-project-app.md` | Domain Concept | Jerarquía `~/.daedalus/workspace.json` → `.daedalus/project.json` → `.daedalus/apps/<app>.json` → `build/<app>/`; responsabilidades de cada modelo |
| `/concepts/schemas.md` | Code Module | 23+ schemas Pydantic (`workspace.py`…`deploy.py`), serialización con validación, 78 tests |
| `/concepts/cli-core.md` | Code Module | 28+ comandos agrupados (core, workspace, app, state, agents, workflow, memory, tools, session, model, guardrails, trace, skills, callbacks, artifacts, code-exec, planning, a2a, streaming, evaluation, grounding, build/run) — solo mutan JSON |
| `/concepts/adk-compiler.md` | Code Module | `adk_generator.py`: features soportadas cap1-8, reglas ADK (single_turn, _route_dispatch con Event(route=), JoinNode, state_schema, skills kebab-case, inyección `_adk_activated_skill_*`, session backends, App wrapper + compaction/cache, gotchas runtime) |
| `/concepts/mcp-compiler.md` | Code Module | `openapi_parser.py` (OAS 3.1 + Swagger 2.0), `mcp_generator.py` (FastMCP + httpx), `docker_generator.py` (Dockerfile + docker-compose, mapeo de puertos, env vars) |
| `/concepts/serialization.md` | Code Module | `loader.py` / `validator.py`: carga y validación de JSON a modelos Pydantic, init de proyectos/apps |
| `/references/docs-map.md` | Reference | Mapa de la documentación: PLAN/ROADMAP/start/context, tutorials cap1-9, estado de cada fase |

## Estructura del bundle resultante

```
context/
├── index.md                       ← hub con links (editar)
├── log.md                         ← entradas de hoy (editar)
├── specs/
│   └── okf-onboarding-daedalus.md ← este spec
└── concepts/
    ├── daedalus-overview.md
    ├── hierarchy-workspace-project-app.md
    ├── schemas.md
    ├── cli-core.md
    ├── adk-compiler.md
    ├── mcp-compiler.md
    ├── serialization.md
    └── references/
        └── docs-map.md
```

Todos los conceptos: frontmatter v0.2 completo (`type`, `title`, `description`,
`sources` con actor `human:carlos` o `team:...`, `generated: {by: agent/pi}`),
contenido en tablas/listas/code fences, enlaces **bundle-relative** (`/concepts/...`),
y links entre conceptos donde apliquen.

## Criterios de aceptación

1. `python3 scripts/okf_check.py --bundle context` → **0 errores, 0 warnings** (el `index.md` lista conceptos; sin links rotos).
2. Los 8 conceptos existen con frontmatter válido y contenido real (no stubs).
3. `context/log.md` registra la creación con fecha de hoy.
4. Sesión `docs` completada por el workflow (spec → design → implement → … → merge).

## Fuera de alcance

- Reescribir la documentación existente en `docs/` (no se toca).
- Implementar features pendientes (cap 9 memoria/RAG, Fase 4 restos, Fase 5, CI/CD).