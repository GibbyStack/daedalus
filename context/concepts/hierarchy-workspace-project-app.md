---
type: Domain Concept
title: Jerarquía Workspace → Project → App
description: Modelo de datos y responsabilidades de DaedalusWorkspace, DaedalusProject y DaedalusApp; principio JSON-only de la CLI.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:26:06Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:31:19Z
sources:
  - id: plan
    resource: /concepts/references/runtime-state.md
    author: human:carlos
    last_modified: 2026-08-23
  - id: ctx
    resource: /concepts/references/runtime-state.md
    author: human:carlos
    last_modified: 2026-08-23
  - id: schema
    resource: src/daedalus/schema
    author: team:daedalus
    last_modified: 2026-08-19
---

# Jerarquía Workspace → Project → App

La jerarquía usuario → proyecto → app es el eje de Daedalus[^plan]:

```
~/.daedalus/workspace.json          DaedalusWorkspace (usuario, proyectos)
 └─ <proyecto>/.daedalus/project.json  DaedalusProject (recursos compartidos)
      └─ .daedalus/apps/<app>.json      DaedalusApp (arquitectura de agentes)
           └─ build/<app>/              código generado (Fase 4-5)
```

## Modelos y responsabilidades

| Modelo | Ubicación | Responsabilidad |
|---|---|---|
| `DaedalusWorkspace` | `~/.daedalus/workspace.json` | Usuario, lista de proyectos (`ProjectReference`), defaults globales (`WorkspaceDefaults`), framework target |
| `DaedalusProject` | `<proyecto>/.daedalus/project.json` | Recursos compartidos: env vars, model presets, tool sets (`ToolSet`), memories, deploy, guardrails, trace, context. Lista de apps. Trae `SCHEMA_VERSION` |
| `DaedalusApp` | `<proyecto>/.daedalus/apps/<app>.json` | Arquitectura de agentes: `state`, `agents`, `workflow`, `session`, `skills`, `callbacks`, `global_instruction`, `artifacts`, `code_exec`, `planning`, `a2a`, `streaming`, `evaluation`, `grounding` |

## Reglas clave

- **CLI = JSON only**: los comandos mutan exclusivamente estos archivos; el
  código Python/TS solo se genera en build (`build/`)[^plan].
- **Contexto es por app**: `DaedalusApp.context: ContextConfig | None`
  (default None, opt-in); `DaedalusProject.context` fue eliminado[^ctx].
- **Model presets**: `model preset` vive a nivel proyecto (p. ej.
  `deepseek` → `deepseek/deepseek-chat`, temp 0.2, max_tokens 2048)[^ctx].

Ver también [schemas](/concepts/schemas.md) y el [mapa de docs](/concepts/references/docs-map.md).

[^plan]: /concepts/references/runtime-state.md — jerarquía y responsabilidades de modelos.
[^ctx]: /concepts/references/runtime-state.md — notas de implementación (context por app, presets).
[^schema]: src/daedalus/schema — definiciones Pydantic.