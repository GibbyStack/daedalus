---
type: Domain Concept
title: Daedalus — visión general
description: "Plataforma Agent-Infrastructure-as-Code (AaC) — diseño de arquitecturas IA en JSON, compilación a Google ADK y servidores MCP."
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:26:06Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:31:19Z
sources:
  - id: start
    resource: /concepts/references/runtime-state.md
    author: human:carlos
    last_modified: 2026-08-23
  - id: plan
    resource: /concepts/references/dx-cookbook.md
    author: human:carlos
    last_modified: 2026-08-23
  - id: pyproject
    resource: pyproject.toml
    author: human:carlos
    last_modified: 2026-07-31
---

# Daedalus — visión general

**Daedalus** es una plataforma de *Agent-Infrastructure-as-Code (AaC)*[^start]:
abstrae, orquesta y compila arquitecturas complejas de IA. En lugar de
programar grafos direccionales, nodos de decisión y servidores de tools a
mano, el desarrollador modela el estado global, la memoria, el enrutamiento y
las integraciones de API (OpenAPI) a través de la CLI interactiva `daedalus`
— y el compilador emite código nativo para Google ADK + servidores MCP
(extensión del proyecto: entornos de ejecución ADK, Docker, LiteLLM)[^plan].

## Principio fundamental

> **Todos los comandos de la CLI solo modifican JSON.** La generación de
> código Python/TypeScript ocurre en el compilador (Fase 4-5)[^plan].

```
~/.daedalus/workspace.json            ← DaedalusWorkspace (usuario)
 └─ <proyecto>/.daedalus/project.json ← DaedalusProject (recursos compartidos)
      └─ .daedalus/apps/<app>.json    ← DaedalusApp (arquitectura de agentes)
           └─ build/<app>/            ← código generado (ADK + MCP)
```

Ver [la jerarquía](/concepts/hierarchy-workspace-project-app.md).

## Fases de desarrollo

| Fase | Contenido | Estado |
|---|---|---|
| 1 | Lenguaje Daedalus (esquemas Pydantic) | ✓ [schemas](/concepts/schemas.md) |
| 2 | CLI core + administración de estado | ✓ [cli-core](/concepts/cli-core.md) |
| 3 | Compilador de tools y MCP | ✓ [mcp-compiler](/concepts/mcp-compiler.md) |
| 4 | Compilador de Google ADK (workflows) | En curso (capítulos 1–8 validados en runtime)[^plan] |
| 5 | Compilación de flujos y pruebas E2E | Pendiente |

## Stack tecnológico

| Componente | Detalle |
|---|---|
| Lenguaje | Python ≥ 3.10 (proyecto usa 3.12) |
| Gestor de paquetes | uv (build backend `uv_build`) |
| Schemas | Pydantic v2 |
| CLI | Click + Rich + Questionary |
| Testing | pytest (78 tests base) |
| Linting | ruff (target py310, line-length 120) |
| Entorno generado | Google ADK 2.6.2 (+mcp), FastMCP + httpx, LiteLLM, Docker |

Paquete: `daedalus` (PyPI futuro `daedalus-cli`); entry point
`daedalus = daedalus.cli.main:main`[^pyproject]. Módulos en
`src/daedalus/{schema,cli,compiler,serialization}`.

## Fuera de alcance (futuro)

- Enriquecimiento con IA (prompts/tool descriptions auto-generados — LiteLLM)
- CI/CD GitHub Actions, publicación PyPI, docs MkDocs

[^start]: /concepts/references/runtime-state.md — definición del proyecto y sus 5 fases.
[^plan]: /concepts/references/dx-cookbook.md — jerarquía, plan de fases, escenarios.
[^pyproject]: pyproject.toml — metadata, deps, scripts.