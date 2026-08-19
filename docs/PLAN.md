# Plan de Implementación - Daedalus

## Arquitectura General

Daedalus es una plataforma Agent-Infrastructure-as-Code (AaC). La CLI `daedalus` permite diseñar arquitecturas de IA mediante una jerarquía de archivos JSON, y luego compilar ese estado a código nativo para frameworks como Google ADK.

**Principio fundamental:** Todos los comandos de la CLI **solo modifican JSON**. La generación de código Python/TypeScript ocurre en Fase 4 (compilador ADK).

### Jerarquía Usuario → Proyecto → App

```
~/.daedalus/workspace.json          DaedalusWorkspace (usuario, proyectos registrados)
 └─ <proyecto>/.daedalus/project.json  DaedalusProject (recursos compartidos)
      └─ .daedalus/apps/<app>.json      DaedalusApp (arquitectura de agentes concreta)
           └─ build/<app>/              Código generado (Fase 4-5)
```

| Modelo | Ubicación | Responsabilidad |
|--------|-----------|-----------------|
| `DaedalusWorkspace` | `~/.daedalus/workspace.json` | Usuario, lista de proyectos, defaults globales |
| `DaedalusProject` | `<proyecto>/.daedalus/project.json` | Recursos compartidos: env vars, model presets, tool sets, memories, deploy, guardrails, trace, context. Lista de apps. |
| `DaedalusApp` | `<proyecto>/.daedalus/apps/<app>.json` | Arquitectura de agentes: state, agents, workflow, session, skills, callbacks, global_instruction, artifacts, code_exec, planning, a2a, streaming, evaluation, grounding. |

---

## Fases de Desarrollo

### Fase 1: Definición del Lenguaje (Daedalus Architecture Language) ← COMPLETADA

- [x] 21 schemas Pydantic (`workspace.py`, `project.py`, `app.py`, `state.py`, `agent.py`, `workflow.py`, `memory.py`, `tools.py`, `session.py`, `model.py`, `guardrails.py`, `trace.py`, `skill.py`, `callbacks.py`, `artifacts.py`, `code_exec.py`, `planning.py`, `a2a.py`, `streaming.py`, `evaluation.py`, `grounding.py`, `context.py`, `deploy.py`)
- [x] Jerarquía Usuario → Proyecto → App
- [x] Serialización/deserialización con validación
- [x] Inicialización de proyectos y apps (`init_project`, `init_app`)
- [x] 78 tests unitarios

### Fase 2: CLI Core y Administración de Estado ← ACTUAL (implementada)

- [x] Dependencias: `click`, `rich`, `questionary`
- [x] Entry point `daedalus` en `pyproject.toml`
- [x] **28 comandos** operando sobre JSON

#### Comandos implementados

| Grupo | Comandos | Nivel |
|-------|----------|-------|
| **Core** | `init`, `status`, `env add`, `project remove` | Workspace + Proyecto |
| **Workspace** | `workspace list`, `workspace add`, `workspace remove` | Workspace |
| **App** | `app create`, `app list`, `app remove`, `app set-global-instruction` | Proyecto + App |
| **State** | `state init`, `state add`, `state show` | App |
| **Agents** | `agents create`, `agents attach` (tools, memories, sub-agents, skills) | App |
| **Workflow** | `workflow set-entry`, `workflow route`, `workflow add-interrupt` | App |
| **Memory** | `memory create` | Proyecto |
| **Tools** | `tools import` | Proyecto |
| **Session** | `session config` | App |
| **Model** | `model preset` | Proyecto |
| **Guardrails** | `guardrails config` | Proyecto |
| **Trace** | `trace config` | Proyecto |
| **Skills** | `skills add`, `skills list` | App |
| **Callbacks** | `callbacks add`, `callbacks list` | App |
| **Artifacts** | `artifacts config` | App |
| **Code Exec** | `code-exec config` | App |
| **Planning** | `planning config` | App |
| **A2A** | `a2a config` | App |
| **Streaming** | `streaming config` | App |
| **Evaluation** | `evaluation config` | App |
| **Grounding** | `grounding config` | App |
| **Build** | `build --app` (stub) | Proyecto + App |

### Fase 3: Compilador de Tools y MCP ← COMPLETADA

Traduce los imports OpenAPI del proyecto en servidores MCP dockerizados funcionales.

#### 3.1 Parser OpenAPI
- [x] **Librería:** `pyyaml`
- [x] **Formatos:** OAS 3.1 (JSON) + Swagger 2.0 (JSON) — `openapi_parser.py`
- [x] Extraer: paths, métodos HTTP, operationId, parámetros (query, path, header), requestBody schema, response schemas
- [x] Output: `list[EndpointInfo]` con operaciones disponibles

#### 3.2 Selector interactivo de endpoints
- [x] `questionary.checkbox` en `tools import`
- [x] Formato: `[x] GET /v1/telemetry/{id} (getTelemetry)`
- [x] Todos pre-seleccionados por default; `--yes` para skip
- [x] Guardar selección en `tool_set.endpoints[]`

#### 3.3 Generador FastMCP
- [x] `mcp_generator.py` — genera `server.py` con:
  - `FastMCP` server instance + `@mcp.tool()` por endpoint
  - `httpx.AsyncClient` apuntando a `target_api_url`
  - path param → argumento de función, query → opcional, requestBody → dict
  - operationId → `snake_case`
  - `run_http_async(transport="streamable-http", allowed_origins=["*"])` con `asyncio.run()`
- [x] `requirements.txt` con `fastmcp` + `httpx`
- [x] Variables de entorno desde `project.environment[]` + `tool_set.target_api_url`

#### 3.4 Generador Docker
- [x] `Dockerfile` por tool set: `python:3.11-slim`, `CMD ["python", "server.py"]`
- [x] `docker-compose.yaml` por tool set (en `build/mcp/<name>/`)
- [x] `docker-compose.mcp.yaml` unificado para `build app`
- [x] Mapeo de puertos desde `tool_set.docker_port`
- [x] Variables de entorno en `docker-compose` `environment:` desde project + tool_set

#### 3.5 Comandos
- [x] `tools import` — parsea + checklist + guarda endpoints
- [x] `tools list` / `tools show` — listar y ver detalle
- [x] `tools mcp-config <name> --port/--api-url` — reconfigurar sin re-importar
- [x] `tools remove <name>` — eliminar tool set
- [x] `build mcp <name>` — compilar un tool set individual
- [x] `run mcp <name>` — ejecutar local (`python server.py`)
- [x] `run mcp <name> --docker` — ejecutar con Docker (`docker build && docker run`)
- [x] `build app` — compilar app completa (antes `build --app`)

### Fase 4: Compilador de Google ADK → PENDIENTE

- Mapeo del estado interno → primitivas ADK
- Generador de agentes + workflows + tools + skills + callbacks

### Fase 5: Compilación de Flujos y Pruebas E2E → PENDIENTE

- Build completo con Docker Compose
- Dry-run cognitivo (`test run`)

---

## Escenarios de Prueba (8/13 documentados)

| # | Escenario | ADK Features | Estado |
|---|-----------|-------------|--------|
| 1 | Triage router → task specialist + MCP | Conditional routing + state + tools | Documentado, fixture |
| 2 | RAG + HITL con aprobación humana | Memory + interrupts + checkpointer | Documentado, fixture |
| 3 | Agent-as-a-Tool (sub-agente) | AgentTool + delegation | Documentado, fixture |
| 4 | Agente simple (1 agente, 0 edges) | Agent simple de ADK | Documentado, fixture |
| 5 | Skills + Callbacks + Global Instruction + Sub-agents | SkillToolset, callbacks, global_instruction, AgentTool | Documentado, fixture |
| 6 | Agente de soporte en tiempo real | Streaming + Grounding + Artifacts | Documentado, fixture |
| 7 | Pipeline de análisis con código | Code Exec + Planning + Evaluation | Documentado, fixture |
| 8 | Agente expuesto vía A2A | A2A Protocol (expose) | Documentado, fixture |
| 9-13 | Pipeline secuencial, paralelo, loop, dynamic workflow, artifacts | Pendientes | Pendiente |

---

## Stack Tecnológico

- **Lenguaje:** Python 3.10+
- **Gestor de paquetes:** uv
- **Schemas:** Pydantic v2
- **CLI:** Click + Rich + Questionary
- **Testing:** pytest (78 tests)
- **Linting:** ruff
