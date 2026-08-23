---
type: Reference
title: Referencia de comandos CLI de Daedalus
description: Sintaxis daedalus [-p <proyecto>] [-a <app>], jerarquía de flags y ejemplos por grupo de comandos.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: cli
    resource: src/daedalus/cli
    author: team:daedalus
    last_modified: 2026-08-19
  - id: original
    resource: "docs/command.md (original conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
---
# Daedalus CLI - Referencia de Comandos

Sintaxis general:

```
daedalus [-p <proyecto>] [-a <app>] <grupo> <comando> [argumentos] [flags]
```

### Jerarquía

```
Workspace →  -p <project>  →  -a <app>
(init, status,   (tools, memory,   (agents, workflow,
 workspace,       model, guardrails,  state, session, skills,
 project, env)    trace, app)         callbacks, build, run, ...)
```

Los flags globales `-p` y `-a` respetan la estructura jerárquica. Si no se especifica `-p`, busca un proyecto subiendo desde el directorio actual.

### Ejemplos rápidos

```bash
# Workspace
daedalus init my-project

# Proyecto (-p)
daedalus -p my-project tools import --source api.yaml --name my_mcp

# App (-p -a)
daedalus -p my-project -a my-app agents create assistant --role worker --prompt "..."
daedalus -p my-project -a my-app workflow set-entry assistant
daedalus -p my-project -a my-app build app
daedalus -p my-project -a my-app run app
```

---

## Core

### `init <nombre>`

Crea un proyecto Daedalus y lo registra en el workspace.

```
$ daedalus init solkos
✔ Proyecto 'solkos' creado en /Users/carlos/daedalus/projects/solkos.
```

### `status`

Muestra el estado del proyecto actual.

```
$ daedalus status
  Proyecto: solkos
  Apps: task-flow, diag-flow, audit-flow
  Tool sets: 3
  Memories: 1
```

### `env add <key>`

Registra una variable de entorno requerida por el proyecto.

| Flag | Descripción |
|------|-------------|
| `--required` | Marca la variable como obligatoria |
| `--description`, `-d` | Descripción de su uso |

```
$ daedalus env add OPENAI_API_KEY --required
✔ Variable 'OPENAI_API_KEY' registrada.
```

### `project remove <name>`

Elimina un proyecto del workspace y borra su directorio.

```
$ daedalus project remove old-project
✔ Proyecto 'old-project' eliminado.
```

---

## Workspace

### `workspace list`

Lista los proyectos registrados.

| Flag | Descripción |
|------|-------------|
| `--verbose`, `-v` | Mostrar paths completos |

### `workspace add <name>`

Registra un proyecto existente en el workspace.

| Flag | Descripción |
|------|-------------|
| `--path` | Ruta del proyecto |

### `workspace remove <name>`

Desregistra un proyecto del workspace (no borra archivos).

---

## App

### `app create <name>`

Crea una app dentro del proyecto.

| Flag | Descripción |
|------|-------------|
| `--target` | Framework destino (default: `google-adk`) |

```
$ daedalus -p solkos app create task-flow
✔ App 'task-flow' creada.
```

### `app list`

Lista las apps del proyecto.

### `app remove <name>`

Elimina una app del proyecto.

### `app set-global-instruction <app>`

Define una instrucción global para todos los agentes de la app.

```
$ daedalus app set-global-instruction task-flow "Siempre responde en español."
✔ Global instruction asignada a 'task-flow'.
```

---

## State

### `state init`

Inicializa el esquema de estado del grafo.

### `state add <field>`

Agrega un campo al estado.

| Flag | Descripción |
|------|-------------|
| `--type` | Tipo de dato (str, int, dict, list) |
| `--reducer` | Comportamiento (overwrite, append) |
| `--default` | Valor por defecto |

```
$ daedalus state add cooler_ref --type str --reducer overwrite
✔ Campo 'cooler_ref' agregado.
```

### `state show`

Muestra el esquema de estado actual.

---

## Agents

### `agents create <name>`

Crea un agente en la app definida con `-a`.

| Flag | Descripción |
|------|-------------|
| `--role`, `-r` | Rol: worker o coordinator (requerido) |
| `--model`, `-m` | Modelo fundacional (default: gemini-1.5-flash) |
| `--prompt`, `-p` | System prompt del agente (requerido) |
| `--description`, `-d` | Descripción del propósito del agente |
| `--preset` | Preset de modelo predefinido |

```
$ daedalus -p solkos -a task-flow agents create support_bot \
    --role worker --model gemini-1.5-pro \
    --prompt "Eres un agente de soporte. Diagnóstica códigos de error." \
    --description "Agente de soporte técnico"
✔ Agente 'support_bot' creado.
```

### `agents attach <name>`

Vincula recursos (herramientas, memorias, sub-agentes, skills) al agente `<name>`.

| Flag | Descripción |
|------|-------------|
| `--tools`, `-t` | Herramientas a vincular (repetible) |
| `--memories`, `-m` | Memorias a vincular (repetible) |
| `--sub-agents`, `-s` | Sub-agentes (Agent-as-a-Tool, repetible) |
| `--skills` | Skills a vincular (repetible) |

```
$ daedalus -p solkos -a task-flow agents attach task_specialist \
    --tools cooler_mcp
✔ Tool 'cooler_mcp' vinculada.

$ daedalus -p solkos -a audit-flow agents attach support_manager \
    --sub-agents telemetry_analyst
✔ Sub-agente 'telemetry_analyst' vinculado (transferencia de control).
```

---

## Workflow

### `workflow set-entry <agent>`

Define el agente de entrada del workflow.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |

```
$ daedalus workflow set-entry triage_router --app task-flow
✔ Entry point: triage_router
```

### `workflow route <source> --to <target>`

Crea una arista entre agentes.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--to` | Agente destino |
| `--type` | Tipo: direct o conditional |
| `--condition-field` | Campo del estado a evaluar |
| `--condition-operator` | Operador |
| `--condition-value` | Valor esperado |

```
$ daedalus workflow route triage_router --to task_specialist \
    --app task-flow --type conditional \
    --condition-field cooler_ref --condition-operator is_not_empty
✔ Edge: triage_router → task_specialist (conditional)
```

### `workflow add-interrupt <agent>`

Configura un punto de interrupción Human-in-the-Loop.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--description`, `-d` | Motivo de la interrupción |

---

## Memory

### `memory create <name>`

Crea una memoria para el proyecto.

| Flag | Descripción |
|------|-------------|
| `--type` | short_term, long_term o hybrid |
| `--vector-db` | Proveedor (pgvector, pinecone, chroma) |
| `--connection-url` | URL de conexión |
| `--table-name` | Nombre de la tabla |

```
$ daedalus memory create manuales_tecnicos --type long_term \
    --vector-db pgvector --connection-url '$PG_VECTOR_URI' \
    --table-name maintenance_docs
✔ Memoria 'manuales_tecnicos' creada.
```

---

## Model

### `model preset <name>`

Crea un preset de modelo reutilizable.

| Flag | Descripción |
|------|-------------|
| `--provider` | Proveedor (gemini, openai, anthropic) |
| `--model` | Nombre del modelo |
| `--temperature` | Temperatura (0.0 - 1.0) |
| `--max-output-tokens` | Tokens máximos de salida |

```
$ daedalus model preset fast --model gemini-1.5-flash --temperature 0.2
✔ Preset 'fast' creado.
```

---

## Session

### `session config`

Configura la persistencia de sesiones.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--type` | in_memory o postgresql |
| `--db-url` | URL de la base de datos |
| `--table-name` | Nombre de la tabla de sesiones |

---

## Tools (MCP y OpenAPI)

### `tools import`

Importa un archivo OpenAPI y selecciona endpoints interactivamente.

| Flag | Descripción |
|------|-------------|
| `--source`, `-s` | Ruta al archivo OpenAPI/Swagger (requerido) |
| `--name`, `-n` | Nombre del tool set (requerido) |
| `--mode`, `-m` | mcp o local (default: mcp) |
| `--docker-port`, `-p` | Puerto para el servidor MCP |
| `--api-url`, `-u` | URL base de la API destino |
| `--yes`, `-y` | Seleccionar todos los endpoints sin checklist |

```
$ daedalus tools import \
    --source ./api-docs/imbera-backend.yaml \
    --name cooler_mcp \
    --docker-port 8080 \
    --api-url '$IMBERA_API_URL'

? Selecciona endpoints para 'cooler_mcp' (13 encontrados):
  [x] POST /v1/coolers/resolve         (getSerialsByCoolerRefs)
  [x] GET  /v1/tasks/by-cooler         (getTasksByCoolers)
  [ ] GET  /v1/coolers/{id}/telemetry  (getCoolerTelemetry)
  ...

✔ Tool set 'cooler_mcp' importado con 2 endpoint(s).
```

### `tools list`

Lista los tool sets del proyecto.

```
$ daedalus tools list
┌───────────────────┬─────────┬───────────┬────────┬─────────────────┐
│ Nombre            │ Source  │ Endpoints │ Puerto │ API URL         │
├───────────────────┼─────────┼───────────┼────────┼─────────────────┤
│ cooler_mcp        │ openapi │         2 │   8080 │ $IMBERA_API_URL │
│ iot_mcp           │ openapi │         1 │   8081 │ $IOT_API_URL    │
└───────────────────┴─────────┴───────────┴────────┴─────────────────┘
```

### `tools show <name>`

Muestra los detalles de un tool set, incluyendo sus endpoints.

```
$ daedalus tools show cooler_mcp

cooler_mcp
  Source: openapi
  Source path: ./api-docs/imbera-backend.yaml
  Mode: docker
  Docker port: 8080
  Target API URL: $IMBERA_API_URL

  Endpoints (2):
    POST /v1/coolers/resolve  (getSerialsByCoolerRefs)
    GET  /v1/tasks/by-cooler  (getTasksByCoolers)
```

### `tools mcp-config <name>`

Reconfigura un tool set MCP sin re-importar.

| Flag | Descripción |
|------|-------------|
| `--port`, `-p` | Nuevo puerto del servidor MCP |
| `--api-url`, `-u` | Nueva URL de la API destino |

```
$ daedalus tools mcp-config cooler_mcp --port 9090
✔ Puerto actualizado a 9090.
✔ Configuración de 'cooler_mcp' guardada.
```

### `tools remove <name>`

Elimina un tool set del proyecto.

| Flag | Descripción |
|------|-------------|
| `--yes`, `-y` | Confirmar sin preguntar |

```
$ daedalus tools remove test_api -y
✔ Tool set 'test_api' eliminado.
```

---

## Guardrails

### `guardrails config`

Configura guardrails de seguridad.

| Flag | Descripción |
|------|-------------|
| `--enabled` | Activar/desactivar |
| `--safety-category` | Categoría de seguridad |
| `--threshold` | Umbral de bloqueo |

---

## Trace

### `trace config`

Configura observabilidad y tracing.

| Flag | Descripción |
|------|-------------|
| `--backend` | Backend (console, cloud-trace, langsmith) |
| `--log-level` | Nivel de log |

---

## Skills

### `skills add <name>`

Agrega un skill a la app.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--path` | Ruta al directorio del skill |

### `skills list`

Lista los skills de la app.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |

---

## Callbacks

### `callbacks add <name>`

Agrega un callback a la app.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--type` | Tipo: before_tool, after_tool, before_agent, after_agent |

### `callbacks list`

Lista los callbacks de la app.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |

---

## Artifacts

### `artifacts config`

Configura el manejo de artifacts.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--max-size-mb` | Tamaño máximo en MB |

---

## Code Exec

### `code-exec config`

Configura la ejecución de código.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--enabled` | Activar/desactivar |

---

## Planning

### `planning config`

Configura el planner del agente.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--enabled` | Activar/desactivar |
| `--thinking-budget` | Budget de tokens de pensamiento |

---

## A2A

### `a2a config`

Configura el protocolo Agent-to-Agent.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--mode` | expose o consume |
| `--url` | URL del agente remoto |

---

## Streaming

### `streaming config`

Configura el streaming de respuestas.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--enabled` | Activar/desactivar |

---

## Evaluation

### `evaluation config`

Configura la evaluación del agente.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--dataset` | Dataset de evaluación |

---

## Grounding

### `grounding config`

Configura el grounding del agente.

| Flag | Descripción |
|------|-------------|
| `--app`, `-a` | App (requerido) |
| `--enabled` | Activar/desactivar |
| `--source` | Fuente de grounding |

---

## Build

### `build app`

Compila una app completa: MCP servers + código ADK + Docker configs. Usa la app definida con `-a`.

| Flag | Descripción |
|------|-------------|
| `--name`, `-n` | Nombre de la app (si no se usa `-a`) |
| `--all` | Compilar todas las apps del proyecto |

```
$ daedalus -p solkos -a task-flow build app

Compilando 'task-flow'...
  ✔ MCP server 'cooler_mcp' generado (936 bytes)
  ✔ Dockerfile generado para 'cooler_mcp'
  ✔ docker-compose.mcp.yaml generado
  ✔ ADK agents.py generado (755 bytes)
  ✔ ADK main.py generado (850 bytes)
✔ Build completado para 'task-flow'.

Output:
  build/app/task-flow/
  ├── mcp/cooler_mcp/          ← server.py + Dockerfile
  ├── adk/                     ← código Google ADK
  │   ├── agents.py
  │   ├── main.py
  │   ├── requirements.txt
  │   └── Dockerfile
  └── docker-compose.yaml      ← orquesta MCP + ADK

### `build mcp <name>`

Compila solo el servidor MCP de un tool set individual.

| Flag | Descripción |
|------|-------------|
| `--port`, `-p` | Puerto del servidor MCP |

```
$ daedalus build mcp cooler_mcp

Compilando MCP 'cooler_mcp'...
  ✔ server.py (936 bytes)
  ✔ Dockerfile (puerto 8080)
  ✔ requirements.txt
  ✔ docker-compose.yaml
✔ MCP server 'cooler_mcp' compilado.

Output: build/mcp/cooler_mcp/
```

---

## Run

### `run mcp <name>`

Ejecuta un servidor MCP previamente compilado con `build mcp`.

| Flag | Descripción |
|------|-------------|
| `--port`, `-p` | Puerto del servidor |
| `--env`, `-e` | Variable de entorno (KEY=VALUE, repetible) |
| `--docker` | Ejecutar con Docker en vez de local |

```
# Modo local (python server.py con streamable-http + CORS)
$ daedalus run mcp cooler_mcp
  ✔ MCP Inspector: http://localhost:5173
  ✔ Servidor: http://localhost:8080

# Modo Docker
$ daedalus run mcp cooler_mcp --docker
  Construyendo imagen...
  ✔ Imagen: daedalus-mcp-cooler_mcp
  ✔ Servidor: http://localhost:8080

# Con variables de entorno custom
$ daedalus run mcp cooler_mcp --port 9090 \
    --env IMBERA_API_URL=https://staging.api.com
```

### `run app <name>`

Ejecuta una app completa con Docker Compose: construye las imágenes, levanta los MCP servers y el runtime ADK en una red compartida.

| Flag | Descripción |
|------|-------------|
| `--env`, `-e` | Variables de entorno extra (repetible) |

```
$ daedalus run app task-flow

Ejecutando app 'task-flow'...
  Construyendo imágenes...
  ✔ cooler_mcp → http://localhost:8080
  ✔ adk → http://localhost:8000

  [dim] Ctrl+C para detener[/]

^C  Contenedores detenidos
```

Los MCP servers que se levantan son solo los que usa la app (filtrados por `build app`). El `docker-compose.yaml` dentro de `build/app/<name>/` ya contiene únicamente los servidores relevantes más el runtime ADK.

---

## Flujo completo de ejemplo

```bash
# 1. Crear proyecto
daedalus init solkos

# 2. Crear app
daedalus -p solkos app create task-flow

# 3. Importar herramientas desde OpenAPI
daedalus -p solkos tools import \
    --source ./api-docs/imbera-backend.yaml \
    --name cooler_mcp --docker-port 8080 \
    --api-url '$IMBERA_API_URL'
# → checklist: seleccionar endpoints

# 4. Crear agentes
daedalus -p solkos -a task-flow agents create triage_router \
    --role coordinator --model gemini-1.5-flash \
    --prompt "Analiza el mensaje y extrae referencias a equipos."

daedalus -p solkos -a task-flow agents create task_specialist \
    --role worker --model gemini-1.5-pro \
    --prompt "Busca tareas activas del equipo usando las herramientas."

# 5. Vincular tool al agente
daedalus -p solkos -a task-flow agents attach task_specialist \
    --tools cooler_mcp

# 6. Configurar workflow
daedalus -p solkos -a task-flow workflow set-entry triage_router
daedalus -p solkos -a task-flow workflow route triage_router --to task_specialist \
    --type conditional --condition-field cooler_ref --condition-operator is_not_empty

# 7. Compilar todo
daedalus -p solkos -a task-flow build app

# 8. Ejecutar la app (levanta MCP + ADK)
daedalus -p solkos -a task-flow run app
```

---

## Jerarquía de comandos

```
daedalus
├── init <nombre>
├── status
├── env add <key> [--required] [--description]
├── project remove <name>
├── workspace list|add|remove
├── app create|list|remove|set-global-instruction
├── state init|add|show
├── agents create|attach
├── workflow set-entry|route|add-interrupt
├── memory create
├── tools import|list|show|mcp-config|remove
├── session config
├── model preset
├── guardrails config
├── trace config
├── skills add|list
├── callbacks add|list
├── artifacts config
├── code-exec config
├── planning config
├── a2a config
├── streaming config
├── evaluation config
├── grounding config
├── build
│   ├── build app [-n <name> | --all]
│   └── build mcp <name> [--port]
└── run
    ├── run mcp <name> [--port] [--env KEY=VALUE] [--docker]
    ├── run app <name> [--env KEY=VALUE]
```
