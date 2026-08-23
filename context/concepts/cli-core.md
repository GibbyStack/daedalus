---
type: Code Module
title: CLI core de Daedalus (28 comandos)
description: CLI interactiva Click+Rich+Questionary que manipula exclusivamente JSON de la jerarquía workspace→project→app.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:26:06Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:31:19Z
sources:
  - id: plan
    resource: /concepts/references/cli-commands.md
    author: human:carlos
    last_modified: 2026-08-23
  - id: main
    resource: src/daedalus/cli/main.py
    author: team:daedalus
    last_modified: 2026-08-19
  - id: commands
    resource: src/daedalus/cli/commands
    author: team:daedalus
    last_modified: 2026-08-19
---

# CLI core de Daedalus (28 comandos)

Fase 2 (completada): CLI interactiva con `click` + `rich` + `questionary`.
Entry point: `daedalus = daedalus.cli.main:main`[^main]. **Todos los comandos
solo modifican JSON** de la jerarquía[^plan] — ver
[la jerarquía](/concepts/hierarchy-workspace-project-app.md).

## Grupos de comandos (registrados en main.py)

| Grupo | Comandos | Nivel |
|---|---|---|
| Core | `init`, `status`, `env add`, `project remove` | Workspace + Proyecto |
| `workspace` | `list`, `add`, `remove` | Workspace |
| `project` | (grupo) | Proyecto |
| `app` | `create`, `list`, `remove`, `set-global-instruction` | Proyecto + App |
| `state` | `init`, `add`, `show` | App |
| `agents` | `create`, `attach` (tools, memories, sub-agents, skills, agent-tools) | App |
| `workflow` | `set-entry`, `route`, `add-interrupt` | App |
| `memory` | `create` | Proyecto |
| `tools` | `import`, `list`, `show`, `mcp-config`, `remove` | Proyecto |
| `session` | `config` | App |
| `model` | `preset` | Proyecto |
| `guardrails` / `trace` | `config` | Proyecto |
| `skills` | `add`, `show`, `list`, `remove`, `link`, `unlink` | Proyecto + App |
| `callbacks` / `artifacts` | `add`/`list` / `config` | App |
| `code-exec` / `planning` / `a2a` / `streaming` / `evaluation` / `grounding` | `config` | App |
| `context` | `config` | App |
| `build` | `mcp <name>`, `app -n <name>` | Proyecto + App |
| `run` | `mcp <name>` [--docker], `app` | |
| `validate` | — | Proyecto + App |

## Detalles relevantes[^plan]

- `tools import` usa `questionary.checkbox` para seleccionar endpoints del
  OpenAPI (`--yes` para skip); guarda `tool_set.endpoints[].selected`.
- `skills add` (proyecto) → `skills link` (app) → `agents attach --skills`
  (agente): cadena de 3 niveles exigida por `validate`.
- `agents attach --agent-tools` = invocación pura (`AgentTool`),
  `--sub-agents` = transferencia de control (`sub_agents=[...]`).
- `context config` es por app (requiere `-a`); `--no-compress --no-cache
  --no-summarizer` limpia el bloque (no hay `context reset` aún).

Ver [compilador ADK](/concepts/adk-compiler.md) y
[mcp-compiler](/concepts/mcp-compiler.md).

[^plan]: /concepts/references/cli-commands.md — tabla de 28 comandos, detalles de Fase 2.
[^main]: src/daedalus/cli/main.py — registro de grupos.
[^commands]: src/daedalus/cli/commands/ — implementación por dominio.