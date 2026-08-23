---
type: Reference
title: Estado runtime del proyecto finanzas (cap1-8)
description: "Contexto para retomar el desarrollo — proyecto demo finanzas (workspace y 5 apps), stack técnico, features del compilador ADK validadas en runtime y gotchas."
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: ctx
    resource: "docs/context.md (original conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---
# Contexto para retomar — Daedalus

## Estado del proyecto

**Capítulo actual:** 8 — completado (sesiones + contexto, demos validadas en runtime)  
**Siguiente:** Capítulo 9 — Memoria y RAG [plan de tutoriales](/concepts/references/tutorials/plan.md)  
**PR:** (pendiente de crear)

## Proyecto `finanzas` (workspace)

```
daedalus -p finanzas status
```

| Campo | Valor |
|-------|-------|
| Ruta | `/Users/carlos/daedalus/projects/finanzas` |
| Model preset | `deepseek` → deepseek/deepseek-chat (temp=0.2, max_tokens=2048) |
| Tool set | `finanzas_mcp` (7 endpoints HermesAI, modo docker, puerto 8080) |
| Env vars | `DEEPSEEK_API_KEY` (required), `TARGET_API_URL` |
| Memories | 0 |
| Context | defaults (compress=True, max=128000, summary=80000) |

## Apps del proyecto

### `finanzas-assistant` (capítulos 2-3)

| Campo | Valor |
|-------|-------|
| Target | google-adk |
| Session | in_memory |
| State | `resource_type` (str, overwrite), `current_action` (str, overwrite) |
| Entry point | `router` |

| Agente | Rol | Tools |
|--------|-----|-------|
| `router` | coordinator | — |
| `category_manager` | worker | finanzas_mcp |
| `assistant` | worker | finanzas_mcp |

| Edge | Tipo |
|------|------|
| router → category_manager | conditional (resource_type equals categories) |
| router → assistant | direct (fallback) |

### `finanzas-chain` (capítulo 4)

| Campo | Valor |
|-------|-------|
| Entry point | `extractor` |
| State | sin campos |
| Agentes | `extractor` (finanzas_mcp), `analyzer`, `reporter` (workers) |
| Edges | extractor → analyzer → reporter (directos) |

### `finanzas-scatter` (capítulo 5)

| Campo | Valor |
|-------|-------|
| Entry point | `coordinator` |
| State | `collected_results` (list, append) |
| Agentes | `coordinator` (coordinator), `wallet_expert`, `loan_expert`, `receivable_expert` (finanzas_mcp), `aggregator` |
| Edges | 3 paralelos coordinator→workers, 3 directos workers→aggregator (JoinNode automático) |

### `finanzas-agenttool` (capítulo 7, Demo 2a — AgentTool)

| Campo | Valor |
|-------|-------|
| Entry point | `main` |
| State | sin campos |
| Agentes | `main` (worker, sin tools), `report_generator` (worker) |
| AgentTool | `main.agent_tools = [report_generator]` → `tools=[AgentTool(agent=report_generator)]` |
| Notas | app mínima: un agente principal con una sola tool-que-es-agente; sin MCP, sin workflow |

### `finanzas-subagent` (capítulo 7, Demo 2b — transferencia)

| Campo | Valor |
|-------|-------|
| Entry point | `main` |
| State | sin campos |
| Agentes | `main` (worker), `budget_advisor` (worker) |
| Sub-agente | `main.sub_agents = [budget_advisor]` → `sub_agents=[budget_advisor]` |
| Notas | app mínima para observar la transferencia de control; sin MCP, sin workflow |

## Stack técnico

| Componente | Versión / Detalle |
|------------|------------------|
| Python | 3.12 |
| Package manager | uv |
| ADK | google-adk 2.6.2 (+ [mcp]) |
| LLM | Deepseek (`deepseek-chat`) vía LiteLlm |
| LiteLLM | 1.95.0 |
| FastAPI | 0.141.1 |
| Uvicorn | 0.52.1 |
| MCP toolset | FastMCP + httpx (timeout=30s) |
| API externa | hermes.json (OpenAPI 3.1, 47 endpoints, solo 7 usados) |

## Compilador — features soportadas

| Feature | Estado |
|---------|--------|
| Agent definition (model + prompt + tools) | ✓ |
| MCP toolset generation | ✓ |
| Agent-as-a-Tool (sub_agents → transfer) | ✓ |
| Agent-as-a-Tool (agent_tools → AgentTool explícito) | ✓ implementado (pendiente validar cap7) |
| Skills Agent Skills ADK (proyecto → link app → agent) | ✓ implementado (pendiente validar cap7) |
| Orden topológico de emisión de agentes | ✓ implementado (pendiente validar cap7) |
| Workflow graph (direct edges / chain) | ✓ (capítulo 4, orden topológico) |
| Workflow graph (conditional routing) | ✓ (capítulo 3, solo operator equals) |
| Workflow graph (parallel fan-out + JoinNode fan-in) | ✓ (capítulo 5) |
| output_key en agentes coordinator | ✓ |
| _route_dispatch con Event(route=...) | ✓ |
| state_schema Pydantic (state fields tipados) | ✓ (capítulo 5) |
| Loop-back edges (ciclos condicionales) | ✓ (capítulo 6) |
| Cap de iteraciones (workflow.max_iterations, default 10) | ✓ (capítulo 6) |
| Planning (react, plan_and_execute, built_in) | ✓ (capítulo 6) |
| Bool/int en _route_dispatch (comparación tipada) | ✓ (capítulo 6) |
| output_schema tipado (bool/int/float) en output_key | ✓ (capítulo 6) |
| Session backends (in_memory, sqlite, postgresql, cloud_sql) | ✓ (capítulo 8, vía session_service_uri) |
| Session backends (redis, firestore) | ✗ (sin backend en ADK 2.6.2 — validate advierte) |
| App wrapper ADK (App + EventsCompactionConfig + ContextCacheConfig) | ✓ (capítulo 8; cache solo Gemini) |
| Memory / RAG (vector DBs) | ✗ |
| Callbacks | ✗ |
| Guardrails | ✗ |
| Streaming | ✗ |
| Grounding | ✗ |
| Code execution | ✗ |
| Evaluation | ✗ |
| A2A | ✗ |
| HITL interrupts | ✗ |
| Reducer semantics (append/merge en output_key) | ✗ (ADK no tiene reducers) |
| ConditionOperators ≠ equals (is_null, not_equals, contains...) | ✗ |

## Detalles de implementación relevantes

- **ModelProvider enum**: `deepseek` agregado
- **Convención ADK**: `root_agent` + `app = App(...)` export desde `agent_<slug>/agent.py`; el loader prefiere `app` (App de ADK) y cae a `root_agent`
- **URL MCP**: debe incluir `/mcp` al final
- **Timeouts**: `httpx.AsyncClient(timeout=30.0)` en MCP tools, `StreamableHTTPConnectionParams(timeout=30.0, sse_read_timeout=300.0)` en ADK
- **docker-compose.yaml**: `env add` registra variables → compose incluye `${VAR:-}` → export antes de `run app`
- **Bug fix**: `TARGET_API_URL` duplicado en YAML si está en `project.environment` + `ts.target_api_url`
- **Workflow edges**: routing map debe ir dentro de tuple `(_route_dispatch, {...}),` no como elemento suelto
- **_route_dispatch**: debe retornar `Event(route=...)`, no string directo
- **Fan-in**: ADK 2.6.2 ejecuta un LlmAgent con N entradas N veces; el JoinNode (`_requires_all_predecessors=True`) espera a todos y pasa `{worker: output}` como input
- **Fan-out**: edges `route=None` desde el mismo nodo se disparan todos en paralelo (asyncio)
- **state_schema**: solo cuando hay workflow y fields; keys con `:` bypassan validación; ADK no tiene reducers (output_key sobrescribe)
- **Ciclos**: `_detect_unconditional_cycles` prohíbe ciclos con edges route=None — el loop-back del cap6 DEBE ser condicional (routed)
- **Fixtures de tests**: task-flow usa `is_not_null` — el generador aún no lo soporta en `_route_dispatch` (comportamiento pre-existente, no rompe tests porque solo se aserta el string)
- **Skills ADK**: nombre debe ser **kebab-case estricto** (el flag SNAKE_CASE_SKILL_NAME de ADK está desactivado); el nombre del directorio debe coincidir con `name` del frontmatter; contenido en `<proyecto>/skills/<name>/SKILL.md`; build copia los dirs a `agent_<slug>/skills/`
- **Skills: 3 niveles** — `skills add` (proyecto, escribe SKILL.md) → `skills link` (app, referencia por nombre) → `agents attach --skills` (agente); validate exige la cadena completa
- **Agent-as-a-Tool: 2 mecanismos** — `--agent-tools` → `AgentTool(agent=...)` en tools (invocación pura); `--sub-agents` → `sub_agents=[...]` (transferencia de control)
- **Orden topológico**: agentes referenciados (sub_agents/agent_tools) se emiten antes que sus padres en el módulo generado
- **Skills + state_schema**: al activar un skill, ADK escribe `_adk_activated_skill_<agente>` en el state y su `State` valida contra `model_fields`; pydantic ≥2.12 prohíbe campos con underscore, así que el generador inyecta la clave tras la clase: `State.model_fields["_adk_activated_skill_<agente>"] = FieldInfo(annotation=list | None)`
- **Workflow nodes single_turn**: regla #8 de ADK — solo agentes chat-mode pueden seguir a START; los nodos de workflow no-entry se emiten con `mode="single_turn"` (ADK estampa su `node_input` como evento user en su branch); el entry queda en chat y los sub-agentes/agent-tools fuera de edges también
- **`_route_dispatch` propaga el mensaje del usuario**: helper `_latest_user_message(ctx)` lee el último evento `author="user"` de `ctx.session.events` y los `Event(route=..., output=user_message)`; sin esto el agente ruteado solo ve la salida del router ("For context:[router] said: ...") y pierde el mensaje original
- **Historial en ADK**: los mensajes viven en `session.events` (no en state); `messages_enabled` de GraphState es legado LangGraph que el compilador ADK no materializa — el state solo lleva campos de routing

## Capítulo 7 — estado

**Agent-as-a-Tool y Skills** — 3 demos en apps separadas:
- Demo 1 (skills) en `finanzas-assistant`: `loan-calculator` + `budget-analyzer` a nivel proyecto → link → attach a `assistant`; `currency-converter` creado y removido. **Validada en runtime** (requirió 2 fixes del compilador: inyección `_adk_activated_skill_*` en model_fields y single_turn/propagación del mensaje en workflow).
- Demo 2a (AgentTool) en `finanzas-agenttool`: `main` + `report_generator` vía `agents attach main --agent-tools report_generator`. Sin MCP, sin workflow (`root_agent = main`). **Validada en runtime.**
- Demo 2b (transferencia) en `finanzas-subagent`: `main` + `budget_advisor` vía `--sub-agents`. Sin MCP, sin workflow. **Validada en runtime.**
- `report_generator`/`budget_advisor` desvinculados y eliminados de `finanzas-assistant` (quedó 3 agentes + 2 skills).
- Ver /concepts/references/tutorials/cap7.md para comandos exactos.

**Compilador implementado y validado:**
1. `SkillToolset` por agente con `load_skill_from_dir(SKILLS_DIR / "<skill>")` en `tools=[...]` + copy de dirs en build
2. `agent.agent_tools` → `AgentTool(agent=<var>)` en tools; `agent.sub_agents` → `sub_agents=[...]`
3. Orden topológico de emisión de agentes (dependencias primero)
4. validate: skills chain proyecto→app→agente, agent_tools existentes, sub/agent-tools alcanzables
5. CLI: `skills add/show/list/remove` (proyecto) + `skills link/unlink` (app); `agents attach/detach --agent-tools`
6. Workflow: nodos no-entry con `mode="single_turn"` (regla #8 ADK) + `_route_dispatch` propaga el mensaje del usuario (validado en runtime con logs LiteLLM)
7. Fixes runtime: inyección de claves internas de ADK en `model_fields` (pydantic ≥2.12), mensajes CLI (`--sub-agents` = transferencia de control), `status` con skills (nombres + descripciones del proyecto) y conteo de state con `messages`
8. Pendiente (no bloquea cap7): re-validar demos cap4/5/6 con el fix de single_turn

## Capítulo 8 — estado

**Persistencia de Sesiones y Contexto** — modifica `finanzas-assistant` (ver /concepts/references/tutorials/cap8.md):
- Backends de sesión: `in_memory` → `memory://`, `sqlite` → `sqlite:///data/sessions.db` (+volumen `./data:/app/data` en compose), `postgresql`/`cloud_sql` → URL con `$VAR` resuelta vía `os.environ` en server.py
- **postgres/cloud_sql**: el `requirements.txt` generado inyecta `sqlalchemy>=2,<3` + `psycopg[binary]>=3` (sqlalchemy es extra `db` de ADK, NO core); el `server.py` normaliza la URL a `postgresql+psycopg://` en runtime (SQLAlchemy async exige driver); `validate` exige `database_url`; el postgres del host se alcanza con `host.docker.internal`, no `localhost`
- `redis`/`firestore`: **sin backend en ADK 2.6.2** (DatabaseSessionService es SQLAlchemy) — `validate` advierte y el build omite `session_service_uri`
- App wrapper: `agent.py` emite `app = App(name="agent_<slug>", root_agent=root_agent, ...)`; el loader de ADK prefiere `app` sobre `root_agent` y el Runner cablea `events_compaction_config`/`context_cache_config` desde la App
- **Contexto es por app** (opt-in): `DaedalusApp.context: ContextConfig | None` (default None) — `context config` requiere `-a` y crea la config al primer uso; `DaedalusProject.context` fue eliminado; `status` y el resumen del build muestran fila `Contexto:`
- Compresión: `EventsCompactionConfig` con triggers configurables — par `token_threshold`+`event_retention_size` y/o par `compaction_interval`+`overlap_size` (ADK exige pares completos; validate lo comprueba); **summarizer explícito** `LlmEventSummarizer(llm=<modelo del entry>)` porque root Workflow no tiene `canonical_model` y sin él la compactación es no-op; con Gemini-string no se emite
- Cache: `context.cache_enabled` → `ContextCacheConfig(ttl_seconds=cache_ttl_minutes*60)` — **solo Gemini** (inerte con LiteLlm/Deepseek)
- Eliminados: `max_context_tokens`/`--max-tokens` (sin hook ADK) y `summary_threshold_tokens` → renombrado `token_threshold`
- **Demos validadas en runtime**: sqlite+volumen con `docker compose restart` (sesión sobrevive), postgres local (deps inyectadas + normalización de driver + `host.docker.internal`), warnings redis/firestore, wrapper App con triggers + summarizer y cache
- **Pendientes menores**: comando `context reset` (volver `app.context` a None) no implementado — hoy se limpia con `--no-compress --no-cache --no-summarizer` o borrando el bloque `context` del JSON; re-validar demos cap4/5/6 con el fix de single_turn
