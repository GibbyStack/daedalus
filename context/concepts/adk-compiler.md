---
type: Code Module
title: Compilador de Google ADK (workflows)
description: adk_generator.py — traducción de DaedalusApp + DaedalusProject a agente/workflow/servidor Python nativo de Google ADK 2.6.2. Features validadas en runtime cap1-8 + gotchas.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:26:06Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:31:19Z
sources:
  - id: ctx
    resource: /concepts/references/runtime-state.md
    author: human:carlos
    last_modified: 2026-08-23
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
  - id: roadmap
    resource: /concepts/references/docs-map.md
    author: human:carlos
    last_modified: 2026-08-23
---

# Compilador de Google ADK (workflows)

Fase 4 (en curso): `src/daedalus/compiler/adk_generator.py` traduce
`DaedalusApp` + `DaedalusProject` a módulos Python nativos de **Google ADK
2.6.2** (+mcp)[^ctx]. Capítulos 1–8 del tutorial validados en runtime.

## Features soportadas (verificadas contra el código)

| Feature | Implementación | Validado runtime |
|---|---|---|
| Agent definition (model + prompt + tools) | `_generate_agent_module` | ✓ |
| MCP toolsets | `_collect_mcp_tools` / `_generate_mcp_vars` | ✓ |
| Agent-as-a-Tool (invocación) | `AgentTool(agent=<var>)` en tools | ✓ cap7 |
| Agent-as-a-Tool (transferencia) | `sub_agents=[...]` | ✓ cap7 |
| Skills ADK | `SkillToolset(load_skill_from_dir(...))` + copy dirs | ✓ cap7 |
| Orden topológico de agentes | `_topological_agents` (deps primero) | ✓ cap7 |
| Grafo directo / chain | `_build_chain` | ✓ cap4 |
| Routing condicional | `_route_dispatch` → `Event(route=...)` | ✓ cap3 |
| Fan-out paralelo + JoinNode fan-in | edges `route=None` + `_requires_all_predecessors=True` | ✓ cap5 |
| `output_key` en coordinadores | — | ✓ |
| `state_schema` Pydantic tipado | `_generate_state_schema_lines` | ✓ cap5 |
| Loop-back condicional + `max_iterations` | `_detect_unconditional_cycles` (prohíbe ciclos incondicionales) | ✓ cap6 |
| Planning (react, plan_and_execute, built_in) | — | ✓ cap6 |
| Comparación tipada (bool/int) en routing | `_condition_if_line` | ✓ cap6 |
| Session backends | `_session_service_uri` (memory/sqlite/postgres/cloud_sql) | ✓ cap8 |
| App wrapper ADK + compaction + cache | `_generate_app_wrapper_lines`; `EventsCompactionConfig` + `ContextCacheConfig` | ✓ cap8 |

**No soportado** (pendiente/limitación ADK 2.6.2): memoria/RAG (cap9),
callbacks, guardrails, streaming, grounding, code_exec, evaluation, A2A,
HITL interrupts, reducers en output_key, `ConditionOperator ≠ equals`,
session backends redis/firestore (no existen en el `DatabaseSessionService`
de ADK 2.6.2)[^roadmap].

## Convenciones y reglas ADK (gotchas — crítico)

- **Export**: `root_agent` + `app = App(...)` desde `agent_<slug>/agent.py`;
  el loader de ADK prefiere `app` y cae a `root_agent`[^ctx].
- **single_turn**: regla #8 — nodos de workflow no-entry se emiten con
  `mode="single_turn"`; el entry queda en chat-mode.
- **`_route_dispatch`** debe retornar `Event(route=..., output=user_message)` —
  nunca string; `_latest_user_message(ctx)` propaga el mensaje original del
  usuario (sin él, el agente ruteado ve solo la salida del router)[^adk].
- **Fan-in**: ADK ejecuta un LlmAgent con N entradas N veces; el JoinNode
  espera a todos y pasa `{worker: output}`.
- **state_schema**: solo cuando hay workflow y fields; keys con `:` bypassan
  validación; ADK no tiene reducers (output_key sobrescribe)[^ctx].
- **Skills**: nombre **kebab-case estricto** (flag SNAKE_CASE_SKILL_NAME de
  ADK desactivado); dir debe coincidir con `name` del frontmatter; contenido
  en `<proyecto>/skills/<name>/SKILL.md`; build copia a `agent_<slug>/skills/`.
- **Pydantic ≥ 2.12**: ADK escribe `_adk_activated_skill_<agente>` en el
  state final y los underscores están prohibidos como campos — el generador
  inyecta la clave tras la clase:
  `State.model_fields["_adk_activated_skill_<agente>"] = FieldInfo(...)`[^ctx].
- **Sesiones**: `in_memory` → `memory://`; `sqlite` → `sqlite:///data/sessions.db`
  con volumen; postgres/cloud_sql → URL normalizada a `postgresql+psycopg://`
  en runtime (`os.environ`), deps `sqlalchemy>=2,<3` + `psycopg[binary]>=3`
  inyectadas; host → `host.docker.internal`[^ctx].
- **MCP URL** debe incluir `/mcp` al final; `httpx.AsyncClient(timeout=30.0)`
  y `StreamableHTTPConnectionParams(timeout=30.0, sse_read_timeout=300.0)`[^ctx].
- **Compaction**: pares configurables `token_threshold`+`event_retention_size`
  o `compaction_interval`+`overlap_size` (ADK exige pares completos);
  **summarizer explícito** `LlmEventSummarizer(llm=<modelo del entry>)`
  requerido (el root Workflow no tiene `canonical_model`); cache solo Gemini.
- **Historial**: los mensajes viven en `session.events` (no en state);
  `messages_enabled` de GraphState es legado LangGraph — no se materializa.

## Pendientes conocidos

- Re-validar demos cap4/5/6 con el fix de single_turn (pendiente cap7).
- `context reset` no implementado (se limpia con flags o editando JSON).
- Escenarios 9–13 de PLAN.md sin diseñar (fase 5).

[^ctx]: /concepts/references/runtime-state.md — notas de implementación cap1-8 con gotchas runtime.
[^adk]: src/daedalus/compiler/adk_generator.py — implementación verificada
(2026-08-23): `single_turn_agents`, `Event(route=`, `_adk_activated_skill_*`,
`EventsCompactionConfig`/`ContextCacheConfig`, `_normalize_postgres_url`.
[^roadmap]: /concepts/references/docs-map.md — Fase 4 pendientes.