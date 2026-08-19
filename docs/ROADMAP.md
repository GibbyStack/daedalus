# Roadmap - Próximas Fases

## Fase 2: CLI Core y Administración de Estado ← COMPLETADA

- [x] 28 comandos implementados sobre JSON
- [x] Jerarquía Workspace → Project → App operativa
- [x] 8 escenarios documentados y validados en dx-guide.md

---

## Fase 3: Compilador de Tools y MCP ← COMPLETADA

### Objetivo
Generar servidores MCP dockerizados funcionales a partir de los `tool_sets` definidos en el proyecto.

### 3.1 Parser OpenAPI
- [x] Agregar dependencia: `pyyaml`
- [x] Leer archivo JSON → extraer paths, métodos, operationId, parámetros, requestBody, responses
- [x] Soportar OAS 3.1 + Swagger 2.0 (hermes.json, coolview.json)
- [x] Poblar `tool_set.endpoints[]` con todas las operaciones encontradas

### 3.2 Selector interactivo de endpoints
- [x] Usar `questionary` checkbox para listar endpoints del YAML/JSON
- [x] Formato: `[x] GET /v1/telemetry/{id} (getTelemetry)`
- [x] Guardar selección en `tool_set.endpoints[].selected`
- [x] Flag `--yes` para seleccionar todos sin interactividad

### 3.3 Generador FastMCP
- [x] Mapeo endpoint → función Python async como tool MCP:
  - path param → argumento de función
  - query param → argumento opcional con default
  - requestBody → dict
  - operationId → `snake_case` como nombre de función
- [x] Generación directa (string formatting, sin Jinja2):
  - `FastMCP` server instance
  - Tool functions con `@mcp.tool()`
  - Cliente HTTP (`httpx`) apuntando a `target_api_url`
  - `asyncio.run(mcp.run_http_async(transport="streamable-http", allowed_origins=["*"]))`
- [x] Template para `requirements.txt` (`fastmcp`, `httpx`)
- [x] Inyectar variables de entorno desde `project.environment[]`
- [x] Output: `build/mcp/<toolset>/server.py`

### 3.4 Generador Docker
- [x] `Dockerfile` por tool set: `python:3.11-slim`, instalar deps, `CMD ["python", "server.py"]`
- [x] `docker-compose.yaml` por tool set (en `build/mcp/<name>/`)
- [x] `docker-compose.mcp.yaml` unificado para `build app`
- [x] Mapeo de puertos desde `tool_set.docker_port`
- [x] Variables de entorno en `docker-compose` `environment:` desde project + tool_set

### 3.5 Comandos
- [x] `tools import` — parsea + checklist + guarda endpoints
- [x] `tools list` — lista tool sets del proyecto
- [x] `tools show <name>` — detalle de un tool set con sus endpoints
- [x] `tools mcp-config <name>` — reconfigurar puerto y API URL post-import
- [x] `tools remove <name>` — eliminar tool set
- [x] `build mcp <name>` — compilar un tool set individual a `build/mcp/<name>/`
- [x] `run mcp <name>` — ejecutar servidor local (`python server.py`)
- [x] `run mcp <name> --docker` — ejecutar con Docker (`docker build && docker run`)
- [x] `build app -n <name>` — compilar app completa (<name>build --app`)`

### Estructura de output

```
build/mcp/<toolset>/                     ← build mcp <name>
  server.py
  Dockerfile
  requirements.txt
  docker-compose.yaml

build/<app>/                             ← build app -n <name>
  mcp/
    <toolset>/
      server.py
      Dockerfile
      requirements.txt
  docker-compose.mcp.yaml
```

---

## Fase 4: Compilador de Google ADK → PENDIENTE

### Objetivo
Traducir `DaedalusApp` + `DaedalusProject` a código Python nativo de Google ADK.

### Tareas
- [ ] Mapeo de agentes Daedalus → `google.adk.Agent`
- [ ] Generador de `agent.py` con system prompt, modelo, tools, skills, callbacks
- [ ] Mapeo de workflow → `google.adk.Workflow` con nodos y edges
- [ ] Generador de `workflow.py` con estado tipado y checkpointers
- [ ] Envoltura de Agent-as-a-Tool → `AgentTool`
- [ ] Configuración de HITL con `Interrupt`
- [ ] Inyección de memoria RAG desde project.memories
- [ ] Inyección de global_instruction en todos los agentes
- [ ] Generador de SkillToolset desde app.skills
- [ ] Generador de callbacks desde app.callbacks
- [ ] Configuración de streaming, grounding, artifacts, code_exec, planning
- [ ] Generador de servidor A2A (expose/consume)
- [ ] Configuración de evaluation con datasets
- [ ] Soporte para `BaseAgent` (agentes no-LLM)

---

## Fase 5: Compilación de Flujos y Pruebas E2E → PENDIENTE

### Objetivo
Cerrar el ciclo validando que la abstracción genera sistemas funcionales.

### Tareas
- [ ] `daedalus build --app <nombre>` — compila código real
- [ ] Levantamiento de infraestructura con Docker Compose
- [ ] Comando `test run` para dry-run cognitivo
- [ ] Ejecutar los 8 escenarios de prueba contra código generado
- [ ] Validación de ruteo, memoria, MCP, HITL en entorno real

---

## Pendientes Transversales

### Documentación de escenarios (5 pendientes)
- [ ] `docs/scene4.md` — Pipeline secuencial multi-paso
- [ ] `docs/scene5.md` — Workflow paralelo con join
- [ ] `docs/scene6.md` — Loop con validación y retry
- [ ] `docs/scene7.md` — Dynamic workflow runtime
- [ ] `docs/scene8.md` — Artifacts compartidos entre agentes

### Infraestructura
- [ ] CI/CD con GitHub Actions (lint + test + typecheck)
- [ ] Publicación en PyPI como `daedalus-cli`
- [ ] Documentación de API con MkDocs

---

## Futuras Mejoras: Enriquecimiento con IA (post-Fase 5)

### Objetivo
Usar IA (LiteLLM + Deepseek) para enriquecer automáticamente la metadata
del proyecto durante la compilación. Siempre con confirmación del usuario.

### Prompt auto-generado
- `--prompt` en `agents create` pasa de **required** a **optional**
- Si no se provee, la IA lo genera a partir de `--description` + `--role` + `--model`
- Si `--description` tampoco existe, `--prompt` vuelve a ser required
- La CLI muestra el prompt generado y pregunta: `¿Usar este prompt? [Y/n/e(ditar)]`
- La descripción del agente se usa como contexto: "Eres {description}. {prompt}"

### Tool description auto-generada (Agent-as-a-Tool)
- Al exportar un agente como tool, la IA genera `tool_description` a partir del
  `system_prompt` y `description` del sub-agente
- El `tool_description` es lo que el LLM padre lee para decidir cuándo invocar la tool
- Ejemplo: system_prompt de "analista de telemetría" → "Ejecuta una auditoría técnica
  de un equipo de refrigeración. Requiere cooler_ref. Devuelve JSON con anomalías."

### Auto-descripción de campos de estado
- `state add` acepta `--description` opcional
- Si no se provee, la IA lo genera a partir del nombre del campo y el contexto de la app

### Pre-build review
- Antes de compilar (`daedalus build`), la IA revisa la arquitectura completa
- Sugiere mejoras: "falta entry point", "agente X tiene tools sin usar",
  "state field Y no es leído por ningún agente", "memoria Z sin vincular a ningún agente"
- El usuario decide si aplicar las sugerencias o compilar igual

### Configuración
- `DAEDALUS_AI_API_KEY` — API key (Deepseek)
- `DAEDALUS_AI_MODEL` — modelo (ej. `deepseek-chat`)
- Proveedor: LiteLLM (compatible con cualquier provider, no solo Deepseek)
- Sin API key configurada → features de IA simplemente no están disponibles (no bloquean)
