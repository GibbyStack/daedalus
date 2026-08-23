---
type: Reference
title: Plan de tutoriales — 12 capítulos
description: Plan detallado con todos los comandos de los 12 capítulos del tutorial DX del proyecto finanzas.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: plan
    resource: "docs/tutorials/plan.md (original conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
---
# Plan de tutoriales — 12 capítulos

Cada capítulo sigue el ciclo: **comandos CLI → validate → build → run → corregir compilador si falla**.

El objetivo es cubrir **todas** las capacidades del [cookbook](/concepts/references/dx-cookbook.md), creando múltiples apps en el proyecto `finanzas`, una por cada patrón de arquitectura, y demostrando cada variante de configuración.

---

## Capítulo 1 — Workspace, proyecto, modelo y herramientas MCP

### Contexto
Inicialización del entorno, configuración del LLM e importación de herramientas desde OpenAPI.

### Apps creadas
Ninguna todavía — solo proyecto y MCP standalone.

### Comandos

```bash
# 1. Limpiar workspace
daedalus workspace list
daedalus workspace remove hermes     # si existe
daedalus workspace remove solkos     # si existe

# 2. Inicializar proyecto
daedalus init finanzas

# 3. Model preset Deepseek
daedalus -p finanzas model preset deepseek \
    --provider deepseek \
    --model-name deepseek-chat \
    --temperature 0.2 \
    --max-tokens 2048

# 4. Copiar OpenAPI spec al proyecto
mkdir -p /Users/carlos/daedalus/projects/finanzas/api-docs
cp /Users/carlos/Desktop/hermes.json \
    /Users/carlos/daedalus/projects/finanzas/api-docs/

# 5. Importar herramientas (checklist interactivo — 7 endpoints)
daedalus -p finanzas tools import \
    --source ./api-docs/hermes.json \
    --name finanzas_mcp \
    --mode mcp \
    --docker-port 8080 \
    --api-url '$TARGET_API_URL'

# 6. Verificar
daedalus -p finanzas tools list
daedalus -p finanzas tools show finanzas_mcp

# 7. Compilar y ejecutar MCP standalone
daedalus -p finanzas build mcp finanzas_mcp
daedalus -p finanzas run mcp finanzas_mcp --port 8080
```

### Endpoints seleccionados
```
GET     /categories
POST    /categories
PUT     /categories/{category_id}
DELETE  /categories/{category_id}
GET     /wallets
GET     /loans
GET     /receivables
```

### Cambios esperados en el compilador
Ninguno — validar que `build mcp` y `run mcp` funcionan.

### Verificación
- 1 proyecto `finanzas`
- 1 model preset `deepseek` (deepseek/deepseek-chat)
- 1 tool set `finanzas_mcp` (7 endpoints, modo docker)
- MCP standalone funcional

---

## Capítulo 2 — App simple con 1 agente

### Contexto
Creación de la primera app, definición de un agente worker y vinculación de herramientas MCP. Patrón más básico: agente único.

### Apps creadas
`finanzas-assistant` (1 agente)

### Patrones cubiertos
Agente único (Single Agent)

### Comandos

```bash
# 1. Crear app
daedalus -p finanzas app create finanzas-assistant \
    --description "Asistente financiero personal con acceso a la API HermesAI"

# 2. Crear agente asistente
daedalus -p finanzas -a finanzas-assistant agents create assistant \
    --role worker \
    --model deepseek-chat \
    --preset deepseek \
    --prompt "Eres un asistente financiero personal. Tienes acceso a una API de finanzas que te permite consultar categorías, billeteras, préstamos y cuentas por cobrar. Responde siempre en español." \
    --description "Asistente financiero principal"

# 3. Vincular herramienta MCP
daedalus -p finanzas -a finanzas-assistant agents attach assistant \
    --tools finanzas_mcp

# 4. Entry point
daedalus -p finanzas -a finanzas-assistant workflow set-entry assistant

# 5. Validar y compilar
daedalus -p finanzas -a finanzas-assistant validate
daedalus -p finanzas -a finanzas-assistant build app
export DEEPSEEK_API_KEY=sk-...
daedalus -p finanzas -a finanzas-assistant run app
```

### Cambios esperados en el compilador
- `LlmAgent` con LiteLlm (deepseek)
- `MCPToolset` con `StreamableHTTPConnectionParams`
- `server.py` con `get_fast_api_app`
- `docker-compose.yaml` con 2 servicios (mcp + adk)

### Verificación
- 1 app `finanzas-assistant`
- 1 agente `assistant` (worker, deepseek-chat, tools=finanzas_mcp)
- Entry point: `assistant`
- App funcional en `http://localhost:8000`

---

## Capítulo 3 — Workflow multi-agente: Router y enrutamiento condicional

### Contexto
Evolución de `finanzas-assistant` con state del grafo, coordinator router y worker especializado con edges condicionales.

### Apps modificadas
`finanzas-assistant` — pasa de 1 agente a 3 agentes con enrutamiento

### Patrones cubiertos
- Enrutador Simple (Router)
- Orquestador de Expertos (Stateless Delegator)

### Variantes de state demostradas
| Tipo | Reducer | Uso |
|------|---------|-----|
| `str` | `overwrite` | `resource_type`, `current_action` |

### Comandos

```bash
# 1. Inicializar estado y agregar campos
daedalus -p finanzas -a finanzas-assistant state init
daedalus -p finanzas -a finanzas-assistant state add resource_type \
    --type str --reducer overwrite
daedalus -p finanzas -a finanzas-assistant state add current_action \
    --type str --reducer overwrite

# 2. Crear router (coordinator)
daedalus -p finanzas -a finanzas-assistant agents create router \
    --role coordinator \
    --model deepseek-chat \
    --preset deepseek \
    --prompt "Analiza el mensaje del usuario y determina a qué recurso financiero se refiere: 'categories', 'wallets', 'loans', o 'receivables'. Actualiza el campo resource_type con el valor detectado." \
    --description "Router que analiza la intención y deriva al especialista correcto"

# 3. Crear category_manager (worker especializado)
daedalus -p finanzas -a finanzas-assistant agents create category_manager \
    --role worker \
    --model deepseek-chat \
    --preset deepseek \
    --prompt "Eres el especialista en categorías financieras. Puedes listar, crear, actualizar y eliminar categorías usando las herramientas disponibles." \
    --description "Especialista en categorías — CRUD completo"

# 4. Vincular herramientas al worker
daedalus -p finanzas -a finanzas-assistant agents attach category_manager \
    --tools finanzas_mcp

# 5. Cambiar entry point al router
daedalus -p finanzas -a finanzas-assistant workflow set-entry router

# 6. Edge condicional: router → category_manager
daedalus -p finanzas -a finanzas-assistant workflow route router \
    --to category_manager \
    --condition-field resource_type \
    --condition-operator equals \
    --condition-value categories \
    --description "Si resource_type=categories, derivar al especialista"

# 7. Edge directo: router → assistant (fallback)
daedalus -p finanzas -a finanzas-assistant workflow route router \
    --to assistant \
    --description "Ruta por defecto para consultas generales"

# 8. Validar y compilar
daedalus -p finanzas -a finanzas-assistant validate
daedalus -p finanzas -a finanzas-assistant build app
daedalus -p finanzas -a finanzas-assistant run app
```

### Cambios esperados en el compilador
- Leer `workflow.edges` → `StateGraph` con nodos y edges
- Leer `workflow.entry_point` → `set_entry_point`
- Leer `state.fields` → typing del grafo
- Leer `Edge.condition` → `add_conditional_edges`

### Verificación
```
daedalus -p finanzas status -a finanzas-assistant
```
- 3 agentes: `router` (coordinator), `category_manager` (worker), `assistant` (worker)
- 2 state fields: `resource_type`, `current_action`
- 2 edges: 1 condicional + 1 directo
- Entry point: `router`

---

## Capítulo 4 — Pipeline Secuencial (Chain)

### Contexto
Nueva app con topología lineal A→B→C. La salida de cada agente alimenta al siguiente. Patrón clásico de procesamiento de datos.

### Apps creadas
`finanzas-chain` (3 agentes en pipeline)

### Patrones cubiertos
Secuencial (Chain / Pipeline)

### Comandos

```bash
# 1. Crear app
daedalus -p finanzas app create finanzas-chain \
    --description "Pipeline de procesamiento financiero: extraer → analizar → reportar"

# 2. Agente 1: extractor
daedalus -p finanzas -a finanzas-chain agents create extractor \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Extraes datos financieros crudos desde las herramientas disponibles. Devuelves los datos en formato estructurado (JSON)." \
    --description "Extrae datos crudos de la API"

# 3. Agente 2: analyzer
daedalus -p finanzas -a finanzas-chain agents create analyzer \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Analizas los datos financieros extraídos. Calculas totales, promedios, tendencias y detectas anomalías. Recibes JSON del extractor." \
    --description "Analiza datos y detecta patrones"

# 4. Agente 3: reporter
daedalus -p finanzas -a finanzas-chain agents create reporter \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Generas un reporte financiero claro y conciso a partir del análisis recibido. Incluyes resumen ejecutivo, hallazgos clave y recomendaciones." \
    --description "Genera el reporte final"

# 5. Vincular herramientas al extractor
daedalus -p finanzas -a finanzas-chain agents attach extractor \
    --tools finanzas_mcp

# 6. Encadenar: extractor → analyzer → reporter (edges directos)
daedalus -p finanzas -a finanzas-chain workflow set-entry extractor
daedalus -p finanzas -a finanzas-chain workflow route extractor --to analyzer \
    --description "Paso 1→2: datos extraídos pasan al analizador"
daedalus -p finanzas -a finanzas-chain workflow route analyzer --to reporter \
    --description "Paso 2→3: análisis pasa al generador de reportes"

# 7. Validar y compilar
daedalus -p finanzas -a finanzas-chain validate
daedalus -p finanzas -a finanzas-chain build app
daedalus -p finanzas -a finanzas-chain run app
```

### Cambios esperados en el compilador
- Múltiples edges directos secuenciales en StateGraph
- Output de un agente como input del siguiente

### Verificación
- 1 app `finanzas-chain` con 3 agentes en pipeline
- 2 edges directos: extractor→analyzer→reporter

---

## Capítulo 5 — Ejecución Paralela (Scatter-Gather / Fan-out Fan-in)

### Contexto
Un coordinator divide la tarea y la envía en paralelo a múltiples workers. Un aggregator consolida los resultados. Usa `EdgeType.PARALLEL`.

### Apps creadas
`finanzas-scatter` (1 coordinator + 3 workers + 1 aggregator)

### Patrones cubiertos
Paralela (Scatter-Gather / Fan-out Fan-in)

### Variantes de state
| Campo | Tipo | Reducer | Propósito |
|-------|------|---------|-----------|
| `collected_results` | `list` | `append` | Acumula resultados de workers paralelos |

### Comandos

```bash
# 1. Crear app
daedalus -p finanzas app create finanzas-scatter \
    --description "Consulta paralela de múltiples recursos financieros"

# 2. Inicializar estado (necesita list con reducer append)
daedalus -p finanzas -a finanzas-scatter state init
daedalus -p finanzas -a finanzas-scatter state add collected_results \
    --type list --reducer append \
    --description "Resultados acumulados de los workers paralelos"

# 3. Coordinator (orquestador)
daedalus -p finanzas -a finanzas-scatter agents create coordinator \
    --role coordinator --model deepseek-chat --preset deepseek \
    --prompt "Recibes una consulta del usuario y la divides en subtareas independientes. No tienes herramientas — solo decides qué workers deben ejecutarse en paralelo y les pasas su parte de la consulta." \
    --description "Orquestador que distribuye trabajo en paralelo"

# 4. Workers especializados (1 por recurso)
daedalus -p finanzas -a finanzas-scatter agents create wallet_expert \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Consultas billeteras y respondes con el saldo y movimientos." \
    --description "Experto en billeteras"
daedalus -p finanzas -a finanzas-scatter agents attach wallet_expert --tools finanzas_mcp

daedalus -p finanzas -a finanzas-scatter agents create loan_expert \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Consultas préstamos y respondes con el estado de cada uno." \
    --description "Experto en préstamos"
daedalus -p finanzas -a finanzas-scatter agents attach loan_expert --tools finanzas_mcp

daedalus -p finanzas -a finanzas-scatter agents create receivable_expert \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Consultas cuentas por cobrar y respondes con los montos pendientes." \
    --description "Experto en cuentas por cobrar"
daedalus -p finanzas -a finanzas-scatter agents attach receivable_expert --tools finanzas_mcp

# 5. Aggregator (consolidador)
daedalus -p finanzas -a finanzas-scatter agents create aggregator \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Recibes los resultados de múltiples workers paralelos (en collected_results) y produces un resumen consolidado para el usuario." \
    --description "Consolida resultados paralelos en una respuesta unificada"

# 6. Fan-out: coordinator → 3 workers (edges paralelos)
daedalus -p finanzas -a finanzas-scatter workflow set-entry coordinator
daedalus -p finanzas -a finanzas-scatter workflow route coordinator \
    --to wallet_expert --type parallel \
    --description "Consultar billeteras en paralelo"
daedalus -p finanzas -a finanzas-scatter workflow route coordinator \
    --to loan_expert --type parallel \
    --description "Consultar préstamos en paralelo"
daedalus -p finanzas -a finanzas-scatter workflow route coordinator \
    --to receivable_expert --type parallel \
    --description "Consultar cuentas por cobrar en paralelo"

# 7. Fan-in: workers → aggregator
daedalus -p finanzas -a finanzas-scatter workflow route wallet_expert \
    --to aggregator --description "Resultado de billeteras al aggregator"
daedalus -p finanzas -a finanzas-scatter workflow route loan_expert \
    --to aggregator --description "Resultado de préstamos al aggregator"
daedalus -p finanzas -a finanzas-scatter workflow route receivable_expert \
    --to aggregator --description "Resultado de cuentas por cobrar al aggregator"

# 8. Validar y compilar
daedalus -p finanzas -a finanzas-scatter validate
daedalus -p finanzas -a finanzas-scatter build app
daedalus -p finanzas -a finanzas-scatter run app
```

### Cambios esperados en el compilador
- Leer `EdgeType.PARALLEL` → `Send()` fan-out en StateGraph
- Leer state reducer `append` → `operator.add` para acumular resultados

### Verificación
- 1 app `finanzas-scatter` con 5 agentes
- 3 edges paralelos (fan-out) + 3 edges directos (fan-in)
- State con `list` + reducer `append`

---

## Capítulo 6 — Supervisor con Bucle de Estado (Stateful Loop)

### Contexto
Un supervisor mantiene estado global y ejecuta workers en un bucle iterativo hasta cumplir el objetivo. Combina state con planning strategies.

### Apps creadas
`finanzas-supervisor` (1 supervisor + 2 workers + loop)

### Patrones cubiertos
- Coordinador / Supervisor (Stateful Loop)
- Planning strategies: ReAct, Plan-and-Execute, BuiltIn (thinking nativo)

### Variantes de state
| Campo | Tipo | Reducer | Propósito |
|-------|------|---------|-----------|
| `goal_completed` | `bool` | `overwrite` | Condición de salida del loop |
| `iterations` | `int` | `overwrite` | Contador de iteraciones |

### Planning strategies a demostrar
| Estrategia | Comando |
|------------|---------|
| ReAct | `--strategy react --max-steps 10` |
| Plan-and-Execute | `--strategy plan_and_execute --max-steps 20` |
| BuiltIn (thinking nativo) | `--strategy built_in` con preset gemini (GEMINI_API_KEY) |

### Comandos

```bash
# 1. Crear app
daedalus -p finanzas app create finanzas-supervisor \
    --description "Supervisor iterativo que coordina workers hasta cumplir el objetivo"

# 2. State con condición de salida
daedalus -p finanzas -a finanzas-supervisor state init
daedalus -p finanzas -a finanzas-supervisor state add goal_completed \
    --type bool --reducer overwrite --default false
daedalus -p finanzas -a finanzas-supervisor state add iterations \
    --type int --reducer overwrite --default 0

# 3. Supervisor
daedalus -p finanzas -a finanzas-supervisor agents create supervisor \
    --role coordinator --model deepseek-chat --preset deepseek \
    --prompt "Coordinador maestro con estado global. Analizas la solicitud, defines un plan, delegas a workers especializados, evalúas el progreso (goal_completed) y decides si continuar iterando o finalizar. No tienes herramientas directas." \
    --description "Supervisor con bucle iterativo"

# 4. Workers
daedalus -p finanzas -a finanzas-supervisor agents create data_fetcher \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Obtienes datos financieros de la API según lo solicitado por el supervisor." \
    --description "Obtiene datos de la API"
daedalus -p finanzas -a finanzas-supervisor agents attach data_fetcher --tools finanzas_mcp

daedalus -p finanzas -a finanzas-supervisor agents create data_analyst \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Analizas los datos obtenidos, calculas métricas y detectas si el objetivo está completo. Actualizas goal_completed=true cuando corresponda." \
    --description "Analiza datos y evalúa completitud"

# 5. Workflow con loop
daedalus -p finanzas -a finanzas-supervisor workflow set-entry supervisor
daedalus -p finanzas -a finanzas-supervisor workflow route supervisor \
    --to data_fetcher --description "Supervisor delega obtención de datos"

daedalus -p finanzas -a finanzas-supervisor workflow route data_fetcher \
    --to data_analyst --description "Datos crudos pasan a análisis"

# Loop: analyst vuelve al supervisor si goal_completed=false
daedalus -p finanzas -a finanzas-supervisor workflow route data_analyst \
    --to supervisor \
    --condition-field goal_completed \
    --condition-operator equals \
    --condition-value false \
    --description "Si no se cumplió el objetivo, volver al supervisor para otra iteración"

# 6. Configurar planificación (empezar con ReAct, luego probar otras)
daedalus -p finanzas -a finanzas-supervisor planning config \
    --enabled --strategy react --max-steps 10

# 6b. Cap de iteraciones del loop (default 10, lo bajamos para la demo)
daedalus -p finanzas -a finanzas-supervisor workflow max-iterations 5

# 7. Validar y compilar
daedalus -p finanzas -a finanzas-supervisor validate
daedalus -p finanzas -a finanzas-supervisor build app
daedalus -p finanzas -a finanzas-supervisor run app

# 8. Probar otras estrategias de planificación
daedalus -p finanzas -a finanzas-supervisor planning config \
    --enabled --strategy plan_and_execute --max-steps 20
daedalus -p finanzas -a finanzas-supervisor build app

# built_in (thinking nativo) → requiere Gemini
daedalus -p finanzas model preset gemini \
    --provider gemini --model-name gemini-2.5-flash \
    --temperature 0.2 --max-tokens 2048
daedalus -p finanzas -a finanzas-supervisor agents edit supervisor \
    --model gemini-2.5-flash --preset gemini
daedalus -p finanzas env add GEMINI_API_KEY --required \
    --description "API key de Google AI Studio"
daedalus -p finanzas -a finanzas-supervisor planning config \
    --enabled --strategy built_in
daedalus -p finanzas -a finanzas-supervisor build app

# Volver a react con Deepseek
daedalus -p finanzas -a finanzas-supervisor agents edit supervisor \
    --model deepseek-chat --preset deepseek
daedalus -p finanzas -a finanzas-supervisor planning config \
    --enabled --strategy react --max-steps 10
daedalus -p finanzas -a finanzas-supervisor build app
```

### Cambios esperados en el compilador
- Ciclos en StateGraph (loop-back edges permitidos)
- Leer `planning` → planner config en agente (PlanReActPlanner / BuiltInPlanner)
- Leer `state.fields` con tipos `bool` e `int`
- Evaluación de condición `goal_completed == false` para loop (comparación tipada)
- Leer `workflow.max_iterations` → cap de seguridad del loop (incrementa `iterations` en cada pasada)

### Verificación
- 1 app `finanzas-supervisor` con 3 agentes y loop
- State con `bool` e `int`
- 3 planning strategies probadas secuencialmente (react, plan_and_execute, built_in)

---

## Capítulo 7 — Agent-as-a-Tool y Skills

### Contexto
Skills Agent Skills (ADK) a nivel proyecto con SKILL.md real, linkeados a `finanzas-assistant`. Dos mecanismos de Agent-as-a-Tool, cada uno en una app mínima propia (un solo agente principal con una sola tool-que-es-agente): `agent_tools` (AgentTool — herramienta pura) en `finanzas-agenttool` y `sub_agents` (transferencia) en `finanzas-subagent`.

### Apps modificadas
- `finanzas-assistant` — se agregan skills (Demo 1); se desvinculan/eliminan los agentes de la Demo 2
- `finanzas-agenttool` (nueva) — `main` + `report_generator` vía `--agent-tools`
- `finanzas-subagent` (nueva) — `main` + `budget_advisor` vía `--sub-agents`

### Patrones cubiertos
- Agent-as-a-Tool (AgentTool)
- Transferencia de control (sub_agents)
- Skills Agent Skills (ADK)

### Comandos

```bash
# 1. Skills a nivel proyecto (SKILL.md con frontmatter + instrucciones)
daedalus -p finanzas skills add loan-calculator \
    --description "Calcula cuotas, intereses y amortización de préstamos" \
    --instructions "## Préstamos\ncuota = P * i / (1 - (1+i)^-n)..."
daedalus -p finanzas skills add currency-converter \
    --description "Convierte montos entre monedas usando tasa del día"
daedalus -p finanzas skills add budget-analyzer \
    --description "Analiza presupuesto y sugiere optimizaciones de gasto"

# 2. Linkear skills a la app y vincularlos al agente
daedalus -p finanzas -a finanzas-assistant skills link loan-calculator
daedalus -p finanzas -a finanzas-assistant skills link currency-converter
daedalus -p finanzas -a finanzas-assistant skills link budget-analyzer
daedalus -p finanzas -a finanzas-assistant agents attach assistant \
    --skills loan-calculator --skills currency-converter --skills budget-analyzer

# 3. Demo CRUD: eliminar skill innecesario (dir + linkeos + agentes)
daedalus -p finanzas skills remove currency-converter -y

# 4. Demo 2a — AgentTool en app mínima finanzas-agenttool
daedalus -p finanzas app create finanzas-agenttool \
    -d "Demo: Agent-as-a-Tool (AgentTool — herramienta pura)"
daedalus -p finanzas -a finanzas-agenttool agents create main \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Eres un asistente financiero. Cuando el usuario pida un reporte financiero, usa la herramienta de reportes disponible." \
    --description "Asistente principal"
daedalus -p finanzas -a finanzas-agenttool agents create report_generator \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Generas reportes financieros consolidados a partir de la información proporcionada por el usuario..." \
    --description "Generador de reportes financieros"
daedalus -p finanzas -a finanzas-agenttool workflow set-entry main
daedalus -p finanzas -a finanzas-agenttool agents attach main \
    --agent-tools report_generator
daedalus -p finanzas -a finanzas-agenttool validate
daedalus -p finanzas -a finanzas-agenttool build app
daedalus -p finanzas -a finanzas-agenttool run app

# 5. Demo 2b — transferencia en app mínima finanzas-subagent
daedalus -p finanzas app create finanzas-subagent \
    -d "Demo: sub-agentes (transferencia de control)"
daedalus -p finanzas -a finanzas-subagent agents create main \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Eres un asistente financiero. Si el usuario quiere optimizar su presupuesto, transfiere el control al asesor de presupuesto." \
    --description "Asistente principal"
daedalus -p finanzas -a finanzas-subagent agents create budget_advisor \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Eres el asesor de presupuesto. Recibes el control de la conversación..." \
    --description "Asesor de presupuesto con transferencia"
daedalus -p finanzas -a finanzas-subagent workflow set-entry main
daedalus -p finanzas -a finanzas-subagent agents attach main \
    --sub-agents budget_advisor
daedalus -p finanzas -a finanzas-subagent validate
daedalus -p finanzas -a finanzas-subagent build app
daedalus -p finanzas -a finanzas-subagent run app

# 6. Listar agentes y limpiar finanzas-assistant
daedalus -p finanzas -a finanzas-agenttool agents list
daedalus -p finanzas -a finanzas-subagent agents list
daedalus -p finanzas -a finanzas-assistant agents detach assistant \
    --agent-tools report_generator --sub-agents budget_advisor
daedalus -p finanzas -a finanzas-assistant agents remove report_generator -y
daedalus -p finanzas -a finanzas-assistant agents remove budget_advisor -y

# 7. Verificación final
daedalus -p finanzas status
```

### Cambios esperados en el compilador
- Leer `agent.skills` → `SkillToolset(skills=[load_skill_from_dir(...)])` por agente
- Copiar directorios `<proyecto>/skills/<name>/` al build
- Leer `agent.agent_tools` → `AgentTool(agent=<var>)` en `tools=[...]`
- `agent.sub_agents` → `sub_agents=[...]` (transferencia)
- Orden topológico de emisión de agentes (dependencias primero)

### Verificación
- `finanzas-assistant` con 5 agentes (router, category_manager, assistant, report_generator, budget_advisor)
- 2 skills en el proyecto (loan-calculator, budget-analyzer); currency-converter eliminado
- assistant: agent-tools=report_generator, subs=budget_advisor, skills=loan-calculator+budget-analyzer

---

## Capítulo 8 — Persistencia de Sesiones y Contexto

### Contexto
Demostración de los backends de sesión soportados por ADK 2.6.2 (`in_memory`, `sqlite` con volumen, `postgresql`, `cloud_sql` vía URL) y configuración de compresión/cache de contexto vía el wrapper `App` de ADK. Se modifica `finanzas-assistant`.

### Apps modificadas
`finanzas-assistant`

### Session backends a demostrar
| Backend | ADK 2.6.2 | Comando |
|---------|-----------|---------|
| In-Memory | ✓ `memory://` | `--persistence in_memory` |
| SQLite (+volumen) | ✓ `sqlite:///data/sessions.db` | `--persistence sqlite --database-url sqlite:///data/sessions.db` |
| PostgreSQL | ✓ `postgresql://` (SQLAlchemy) | `--persistence postgresql --database-url '$DATABASE_URL' --dialect postgresql` |
| Cloud SQL | ✓ (misma URL postgres) | `--persistence cloud_sql --database-url '$CLOUD_SQL_URL' --dialect postgresql` |
| Redis | ✗ sin backend en ADK | `validate` advierte — no soportado |
| Firestore | ✗ sin backend en ADK | `validate` advierte — no soportado |

### Comandos

```bash
# 1. SQLite local con volumen (persistencia que sobrevive reinicios)
daedalus -p finanzas -a finanzas-assistant session config \
    --persistence sqlite --database-url sqlite:///data/sessions.db
daedalus -p finanzas -a finanzas-assistant build app
# run app → conversar → docker compose restart adk → misma sesión

# 2. PostgreSQL (docker run postgres:16 + DATABASE_URL)
daedalus -p finanzas env add DATABASE_URL --required --description "URL de PostgreSQL"
daedalus -p finanzas -a finanzas-assistant session config \
    --persistence postgresql --database-url '$DATABASE_URL' --dialect postgresql
daedalus -p finanzas -a finanzas-assistant build app

# 3. Cloud SQL (nota: misma URL, sin ejecutar sin GCP)
daedalus -p finanzas -a finanzas-assistant session config \
    --persistence cloud_sql --database-url '$CLOUD_SQL_URL' --dialect postgresql
daedalus -p finanzas env add CLOUD_SQL_URL --required --description "Cloud SQL connection"

# 4. Redis/Firestore: validate advierte (no soportado por ADK 2.6.2)
daedalus -p finanzas -a finanzas-assistant session config \
    --persistence redis --redis-url '$REDIS_URL'
daedalus -p finanzas -a finanzas-assistant validate

# 5. Volver a in-memory
daedalus -p finanzas -a finanzas-assistant session config --persistence in_memory

# 6. Contexto: compresión (App wrapper + EventsCompactionConfig, por app)
daedalus -p finanzas -a finanzas-assistant context config \
    --compress --token-threshold 40000 --retention-events 20
daedalus -p finanzas -a finanzas-assistant build app

# 6b. Alternativa sliding-window (o ambos triggers juntos)
daedalus -p finanzas -a finanzas-assistant context config \
    --compaction-interval 3 --overlap-size 1

# 7. Contexto: cache (ContextCacheConfig — solo Gemini, inerte con LiteLlm)
daedalus -p finanzas -a finanzas-assistant context config --cache --cache-ttl 60
daedalus -p finanzas -a finanzas-assistant build app

# 8. Restaurar defaults
daedalus -p finanzas -a finanzas-assistant context config --no-compress
daedalus -p finanzas -a finanzas-assistant context config --no-cache

# 9. Validar
daedalus -p finanzas -a finanzas-assistant validate
```

### Cambios esperados en el compilador
- `server.py`: `session_service_uri` según `session.persistence` (memory://, sqlite://..., URLs $VAR → os.environ)
- `agent.py`: `app = App(name="agent_<slug>", root_agent=root_agent, ...)` con `EventsCompactionConfig` (compress) y `ContextCacheConfig` (cache)
- compose: volumen `./data:/app/data` cuando `persistence=sqlite`
- validate: warning para redis/firestore

### Verificación
- 4 backends de sesión probados (in_memory, sqlite+volumen con restart, postgresql, cloud_sql como nota)
- redis/firestore documentados como no soportados (warning de validate)
- Contexto con compresión y cache generados en el App wrapper
- 2 variables de entorno registradas (DATABASE_URL, CLOUD_SQL_URL)


---

## Capítulo 9 — Memoria y Bases de Conocimiento

### Contexto
Creación de memorias con los 3 tipos y 4 proveedores de Vector DB. Se vinculan a agentes de diferentes apps.

### Apps modificadas
- `finanzas-assistant` (memoria principal)
- `finanzas-chain` (memoria para el analyzer)
- `finanzas-supervisor` (memoria para el supervisor)

### Memory types a demostrar
| Tipo | Comando |
|------|---------|
| Short-Term | `--type short_term --max-messages 50` |
| Long-Term | `--type long_term --vector-db chromadb` |
| Hybrid | `--type hybrid --max-messages 30 --vector-db pgvector` |

### Vector DB providers a demostrar
| Provider | Comando |
|----------|---------|
| ChromaDB | `--vector-db chromadb --connection-url '$CHROMA_URL'` |
| Pinecone | `--vector-db pinecone --connection-url '$PINECONE_URL'` |
| pgvector | `--vector-db pgvector --connection-url '$PG_VECTOR_URI'` |
| Vertex AI | `--vector-db vertex_ai --connection-url '$VERTEX_AI_ENDPOINT'` |

### Comandos

```bash
# 1. Memoria short-term para el router (ventana deslizante)
daedalus -p finanzas memory create recent_context \
    --type short_term --max-messages 50 \
    --description "Últimos 50 mensajes para contexto inmediato"
daedalus -p finanzas -a finanzas-assistant agents attach router \
    --memories recent_context

# 2. Memoria long-term con ChromaDB
daedalus -p finanzas memory create finanzas_kb \
    --type long_term --vector-db chromadb \
    --connection-url '$CHROMA_URL' --table finanzas_embeddings \
    --description "Base de conocimiento financiero con ChromaDB"
daedalus -p finanzas -a finanzas-assistant agents attach assistant \
    --memories finanzas_kb
daedalus -p finanzas env add CHROMA_URL --description "URL de ChromaDB"

# 3. Memoria long-term con Pinecone (para el analyzer del pipeline)
daedalus -p finanzas memory create market_data \
    --type long_term --vector-db pinecone \
    --connection-url '$PINECONE_URL' --table market_insights \
    --description "Datos históricos de mercado en Pinecone"
daedalus -p finanzas -a finanzas-chain agents attach analyzer --memories market_data
daedalus -p finanzas env add PINECONE_URL --description "URL de Pinecone"

# 4. Memoria hybrid con pgvector (para el supervisor)
daedalus -p finanzas memory create plan_history \
    --type hybrid --max-messages 30 --vector-db pgvector \
    --connection-url '$PG_VECTOR_URI' --table supervisor_plans \
    --description "Historial de planes y decisiones del supervisor"
daedalus -p finanzas -a finanzas-supervisor agents attach supervisor \
    --memories plan_history

# 5. Memoria long-term con Vertex AI
daedalus -p finanzas memory create enterprise_kb \
    --type long_term --vector-db vertex_ai \
    --connection-url '$VERTEX_AI_ENDPOINT' --table vertex_embeddings \
    --description "Knowledge base empresarial en Vertex AI"
daedalus -p finanzas env add VERTEX_AI_ENDPOINT --description "Vertex AI endpoint"

# 6. Demo CRUD: editar y listar memorias
daedalus -p finanzas memory edit finanzas_kb \
    --description "Base de conocimiento financiero con documentos HermesAI actualizados"
daedalus -p finanzas memory list

# 7. Validar y compilar todas las apps
daedalus -p finanzas -a finanzas-assistant validate
daedalus -p finanzas -a finanzas-assistant build app
daedalus -p finanzas -a finanzas-chain validate
daedalus -p finanzas -a finanzas-chain build app
daedalus -p finanzas -a finanzas-supervisor validate
daedalus -p finanzas -a finanzas-supervisor build app
```

### Cambios esperados en el compilador
- Leer `agent.memories` + `project.memories` → RAG / Vector DB config
- Short-term: sliding window memory en sesión
- Long-term: vector store retrieval (ChromaDB, Pinecone, pgvector, Vertex AI)
- Hybrid: combinación de ambos

### Verificación
- 5 memorias creadas (1 short-term, 3 long-term con diferentes DBs, 1 hybrid)
- 3 apps con memorias vinculadas a diferentes agentes
- 3 variables de entorno para conexiones de Vector DB

---

## Capítulo 10 — Callbacks, Guardrails y Human-in-the-Loop

### Contexto
Hooks del ciclo de vida, seguridad y pausas para intervención humana en `finanzas-assistant`.

### Apps modificadas
`finanzas-assistant`

### Callback points a demostrar
| Punto | Comando |
|-------|---------|
| Before Model | `--point before_model` |
| After Model | `--point after_model` |
| Before Tool | `--point before_tool` |
| After Tool | `--point after_tool` |
| Before Agent | `--point before_agent` |
| After Agent | `--point after_agent` |
| On Error | `--point on_error` |

### Comandos

```bash
# === CALLBACKS (7 puntos de inyección) ===

# 1. Before Model: log del prompt
daedalus -p finanzas -a finanzas-assistant callbacks add log_prompt \
    --point before_model --description "Log del prompt antes de enviar al LLM"

# 2. After Model: filtrar datos sensibles
daedalus -p finanzas -a finanzas-assistant callbacks add sanitize_output \
    --point after_model --description "Filtra DNI, tarjetas y datos sensibles del output"

# 3. Before Tool: auditoría
daedalus -p finanzas -a finanzas-assistant callbacks add audit_trail \
    --point before_tool --description "Registra timestamp, tool y argumentos"

# 4. After Tool: validar resultado
daedalus -p finanzas -a finanzas-assistant callbacks add validate_result \
    --point after_tool --description "Valida que el resultado de la tool sea coherente"

# 5. Before Agent: verificar permisos (scoped a category_manager)
daedalus -p finanzas -a finanzas-assistant callbacks add preflight_check \
    --point before_agent --agent category_manager \
    --description "Verifica permisos antes de ejecutar el agente de categorías"

# 6. After Agent: log de resultado
daedalus -p finanzas -a finanzas-assistant callbacks add postflight_log \
    --point after_agent --description "Log del resultado final del agente"

# 7. On Error: notificar al admin
daedalus -p finanzas -a finanzas-assistant callbacks add error_handler \
    --point on_error --description "Captura errores y notifica al administrador"

# 8. Demo CRUD: editar y eliminar callbacks
daedalus -p finanzas -a finanzas-assistant callbacks edit audit_trail \
    --description "Audita tool calls y respuestas del LLM con timestamp UTC"
daedalus -p finanzas -a finanzas-assistant callbacks remove sanitize_output
daedalus -p finanzas -a finanzas-assistant callbacks list

# === GUARDRAILS ===

# 9. Configurar guardrails
daedalus -p finanzas -a finanzas-assistant guardrails config \
    --enabled --block-prompt-injection --max-input-length 4000

# === HUMAN-IN-THE-LOOP ===

# 10. Interrupción antes de modificar categorías
daedalus -p finanzas -a finanzas-assistant workflow add-interrupt category_manager \
    --when before --description "Confirmar antes de crear/editar/eliminar categorías"

# 11. Interrupción después del router (revisar decisión)
daedalus -p finanzas -a finanzas-assistant workflow add-interrupt router \
    --when after --description "Revisar decisión de enrutamiento antes de ejecutar"

# 12. Validar y compilar
daedalus -p finanzas -a finanzas-assistant validate
daedalus -p finanzas -a finanzas-assistant build app
daedalus -p finanzas -a finanzas-assistant run app
```

### Cambios esperados en el compilador
- Leer `callbacks` → hooks del ciclo de vida (`before_model_callback`, `after_tool_callback`, etc.)
- Leer `guardrails` → `SafetySettings` en `GenerateContentConfig`
- Leer `workflow.interrupts` → `interrupt_before` / `interrupt_after` en StateGraph

### Verificación
- 7 callbacks creados (6 después de eliminar sanitize_output)
- 1 callback scoped a category_manager (preflight_check)
- Guardrails enabled con block_prompt_injection
- 2 interrupts: category_manager (before), router (after)

---

## Capítulo 11 — Capacidades Avanzadas

### Contexto
Streaming, grounding, code execution, evaluation, trace y artifacts. Todas las variantes en `finanzas-assistant`.

### Apps modificadas
`finanzas-assistant`

### Cobertura de variantes

| Capacidad | Variantes |
|-----------|-----------|
| Streaming | text, audio, video, bidirectional (4 modos) |
| Grounding | google_search, enterprise (2 modos) × threshold tuning |
| Code Exec | python, javascript, bash (3 lenguajes) × sandbox/no-sandbox |
| Evaluation | dataset + conformance (2 modos) × 11 criterios |
| Trace | console, google_cloud_trace, langsmith, none (4 backends) |
| Artifacts | local, gcs, s3 (3 storages) × versioning |

### Comandos

```bash
# === STREAMING (4 modos) ===

# 1. Texto token por token
daedalus -p finanzas -a finanzas-assistant streaming config --enabled --mode text
daedalus -p finanzas -a finanzas-assistant build app

# 2. Audio con voz
daedalus -p finanzas -a finanzas-assistant streaming config \
    --enabled --mode audio --voice Puck --format pcm16
daedalus -p finanzas -a finanzas-assistant build app

# 3. Video
daedalus -p finanzas -a finanzas-assistant streaming config \
    --enabled --mode video
daedalus -p finanzas -a finanzas-assistant build app

# 4. Bidireccional con interrupciones
daedalus -p finanzas -a finanzas-assistant streaming config \
    --enabled --mode bidirectional --interruptions
daedalus -p finanzas -a finanzas-assistant build app

# Volver a text
daedalus -p finanzas -a finanzas-assistant streaming config --enabled --mode text

# === GROUNDING (2 modos) ===

# 5. Google Search
daedalus -p finanzas -a finanzas-assistant grounding config \
    --enabled --google-search --threshold 0.7
daedalus -p finanzas env add GOOGLE_API_KEY --required \
    --description "API key de Google Cloud"
daedalus -p finanzas -a finanzas-assistant build app

# 6. Probar thresholds
daedalus -p finanzas -a finanzas-assistant grounding config --threshold 0.5
daedalus -p finanzas -a finanzas-assistant grounding config --threshold 0.9
daedalus -p finanzas -a finanzas-assistant grounding config --threshold 0.0

# === CODE EXECUTION (3 lenguajes) ===

# 7. Python sandbox
daedalus -p finanzas -a finanzas-assistant code-exec config \
    --enabled --language python --sandbox --timeout 30
daedalus -p finanzas -a finanzas-assistant build app

# 8. JavaScript sandbox
daedalus -p finanzas -a finanzas-assistant code-exec config \
    --enabled --language javascript --sandbox --timeout 20
daedalus -p finanzas -a finanzas-assistant build app

# 9. Bash sandbox
daedalus -p finanzas -a finanzas-assistant code-exec config \
    --enabled --language bash --sandbox --timeout 10
daedalus -p finanzas -a finanzas-assistant build app

# Volver a Python
daedalus -p finanzas -a finanzas-assistant code-exec config \
    --enabled --language python --sandbox --timeout 60

# === EVALUATION ===

# 10. Dataset + conformance
daedalus -p finanzas -a finanzas-assistant evaluation config \
    --enabled \
    --dataset ./eval/finanzas.evalset.json \
    --conformance --conformance-path ./tests/conformance
daedalus -p finanzas -a finanzas-assistant build app

# === TRACE (4 backends) ===

# 11. Console (default)
daedalus -p finanzas trace config --backend console --log-level DEBUG
daedalus -p finanzas -a finanzas-assistant build app

# 12. Google Cloud Trace
daedalus -p finanzas trace config --backend google_cloud_trace \
    --project-id my-gcp-project --log-level INFO
daedalus -p finanzas -a finanzas-assistant build app

# 13. LangSmith
daedalus -p finanzas trace config --backend langsmith \
    --api-key '$LANGSMITH_API_KEY' --log-level INFO
daedalus -p finanzas env add LANGSMITH_API_KEY --description "LangSmith API key"
daedalus -p finanzas -a finanzas-assistant build app

# 14. Deshabilitar trace
daedalus -p finanzas trace config --backend none

# === ARTIFACTS ===

# 15. Local storage
daedalus -p finanzas -a finanzas-assistant artifacts config \
    --enabled --storage local --max-size 25 --versioning
daedalus -p finanzas -a finanzas-assistant build app

# 16. GCS
daedalus -p finanzas -a finanzas-assistant artifacts config \
    --enabled --storage gcs --path gs://finanzas-artifacts --max-size 50
daedalus -p finanzas -a finanzas-assistant build app

# 17. S3
daedalus -p finanzas -a finanzas-assistant artifacts config \
    --enabled --storage s3 --path s3://finanzas-artifacts --max-size 50
daedalus -p finanzas -a finanzas-assistant build app

# 18. Validar
daedalus -p finanzas -a finanzas-assistant validate
```

### Cambios esperados en el compilador
- Leer `streaming` → `StreamingResponse` en FastAPI + `streaming=True`
- Leer `grounding` → `tools=[GoogleSearch()]` en `LlmAgent`
- Leer `code_exec` → `code_executor=` en `LlmAgent`
- Leer `evaluation` → script `eval.py` generado
- Leer `trace` → config de OpenTelemetry / Langfuse
- Leer `artifacts` → configuración de storage (local/GCS/S3)

### Verificación
- 4 modos de streaming probados
- 2 modos de grounding con 3 thresholds
- 3 lenguajes de code exec
- Evaluation con dataset + conformance
- 3 backends de trace (console, cloud trace, langsmith)
- 3 storages de artifacts (local, gcs, s3)

---

## Capítulo 12 — A2A, Deploy y Limpieza CRUD Final

### Contexto
Red de agentes A2A con app que expone y app que consume. Configuración de deploy. Operaciones CRUD de limpieza en todas las apps.

### Apps creadas/modificadas
- `finanzas-assistant` → expone agentes vía A2A
- `finanzas-consumer` (nueva, proyecto `finanzas-consumer`) → consume agentes remotos
- `finanzas-a2a-network` (nueva, proyecto separado) → red A2A completa

### Patrones cubiertos
Red de Agentes (A2A)

### Deploy targets a demostrar
| Target | Uso |
|--------|-----|
| Docker Compose | default local dev |
| Cloud Run | producción serverless |
| GKE | Kubernetes |
| Agent Runtime | Google managed |
| Custom | deploy personalizado |

### Comandos

```bash
# === A2A: EXPONER (finanzas-assistant) ===

# 1. Exponer router y assistant vía A2A
daedalus -p finanzas -a finanzas-assistant a2a config \
    --enabled --mode expose \
    --agent router --agent assistant \
    --service-name finanzas-a2a
daedalus -p finanzas -a finanzas-assistant validate
daedalus -p finanzas -a finanzas-assistant build app

# === A2A: CONSUMIR (nuevo proyecto finanzas-consumer) ===

# 2. Crear proyecto separado para A2A consumer
daedalus init finanzas-consumer

# 3. Model preset y app
daedalus -p finanzas-consumer model preset deepseek \
    --provider deepseek --model-name deepseek-chat --temperature 0.2 --max-tokens 2048
daedalus -p finanzas-consumer app create remote-analyst \
    --description "Consume agentes remotos vía A2A"

# 4. Agente que consume remotos
daedalus -p finanzas-consumer -a remote-analyst agents create aggregator \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Orquestas consultas a agentes financieros remotos vía A2A. Recibes la pregunta del usuario, consultas a los agentes remotos y consolidas la respuesta." \
    --description "Agregador A2A de agentes financieros remotos"

daedalus -p finanzas-consumer -a remote-analyst workflow set-entry aggregator

# 5. Configurar consumo A2A
daedalus -p finanzas-consumer -a remote-analyst a2a config \
    --enabled --mode consume \
    --remote-url http://finanzas-assistant:8001 \
    --remote-name router
daedalus -p finanzas-consumer -a remote-analyst validate
daedalus -p finanzas-consumer -a remote-analyst build app

# === DEPLOY ===

# 6. Probar deploy targets en finanzas-assistant
daedalus -p finanzas deploy config --target docker_compose \
    --service-name finanzas-local --memory 2Gi --cpu 2 --min-instances 0 --max-instances 3
daedalus -p finanzas -a finanzas-assistant build app

daedalus -p finanzas deploy config --target cloud_run \
    --project-id my-gcp-project --region us-central1 \
    --service-name finanzas-agent --memory 1Gi --cpu 1 \
    --min-instances 0 --max-instances 10
daedalus -p finanzas -a finanzas-assistant build app

daedalus -p finanzas deploy config --target gke \
    --project-id my-gcp-project --region us-east1 \
    --service-name finanzas-k8s --memory 4Gi --cpu 4
daedalus -p finanzas -a finanzas-assistant build app

daedalus -p finanzas deploy config --target agent_runtime \
    --project-id my-gcp-project --region europe-west1
daedalus -p finanzas -a finanzas-assistant build app

daedalus -p finanzas deploy config --target custom \
    --service-name finanzas-onprem --memory 8Gi --cpu 4 --min-instances 2 --max-instances 20
daedalus -p finanzas -a finanzas-assistant build app

# Volver a docker-compose
daedalus -p finanzas deploy config --target docker_compose

# === LIMPIEZA CRUD FINAL ===

# 7. Desvincular recursos (detach)
daedalus -p finanzas -a finanzas-assistant agents detach assistant \
    --memories finanzas_kb
daedalus -p finanzas -a finanzas-assistant agents detach assistant \
    --skills budget_analyzer

# 8. Modificar state
daedalus -p finanzas -a finanzas-assistant state edit current_action --default "none"
daedalus -p finanzas -a finanzas-supervisor state edit iterations --default 0

# 9. Eliminar resources obsoletos
daedalus -p finanzas -a finanzas-assistant workflow remove-interrupt \
    category_manager --when before
daedalus -p finanzas -a finanzas-assistant workflow remove-interrupt \
    router --when after
daedalus -p finanzas -a finanzas-chain workflow remove-route extractor \
    --to analyzer
daedalus -p finanzas env remove CHROMA_URL
daedalus -p finanzas -a finanzas-assistant skills remove budget_analyzer
daedalus -p finanzas memory remove enterprise_kb

# 10. CRUD de model presets
daedalus -p finanzas model list
daedalus -p finanzas model edit deepseek --temperature 0.3 --max-tokens 4096
daedalus -p finanzas -a finanzas-assistant build app

# 11. Validación final de todas las apps
daedalus -p finanzas -a finanzas-assistant validate
daedalus -p finanzas -a finanzas-chain validate
daedalus -p finanzas -a finanzas-scatter validate
daedalus -p finanzas -a finanzas-supervisor validate
daedalus -p finanzas status

# 12. Build final
daedalus -p finanzas -a finanzas-assistant build app
daedalus -p finanzas -a finanzas-chain build app
daedalus -p finanzas -a finanzas-scatter build app
daedalus -p finanzas -a finanzas-supervisor build app
```

### Cambios esperados en el compilador
- Leer `a2a` → endpoint A2A en `server.py`
- Leer `deploy` → templates de deploy (Dockerfile, cloudbuild.yaml, k8s manifests, etc.)

### Verificación final
```
daedalus -p finanzas status
```
- 4 apps en proyecto `finanzas`
- 1 app en proyecto `finanzas-consumer`
- Todas pasan `validate`
- Build exitoso para todas

---

## Resumen de cobertura

### Apps creadas (6)

| App | Proyecto | Agentes | Patrón principal |
|-----|----------|---------|-----------------|
| `finanzas-assistant` | finanzas | 3 (router, category_manager, assistant) + 2 skills | Router + Skills |
| `finanzas-agenttool` | finanzas | 2 (main, report_generator) | Agent-as-a-Tool (AgentTool) |
| `finanzas-subagent` | finanzas | 2 (main, budget_advisor) | Agent-as-a-Tool (transferencia) |
| `finanzas-chain` | finanzas | 3 (extractor, analyzer, reporter) | Pipeline secuencial |
| `finanzas-scatter` | finanzas | 5 (coordinator, 3 experts, aggregator) | Scatter-Gather paralelo |
| `finanzas-supervisor` | finanzas | 3 (supervisor, data_fetcher, data_analyst) | Stateful loop |
| `remote-analyst` | finanzas-consumer | 1 (aggregator) | A2A consume |
| (implícita) | finanzas-a2a-network | N agentes independientes | Red A2A pura |

### Variantes de configuración cubiertas

| Categoría | Variantes probadas |
|-----------|-------------------|
| State field types | 6/6 (str, int, float, bool, dict, list) |
| State reducers | 3/3 (overwrite, append, merge) |
| Session backends | 4/4 soportados por ADK (in_memory, sqlite, postgresql, cloud_sql); redis/firestore sin backend en ADK 2.6.2 (validate advierte) |
| Memory types | 3/3 (short_term, long_term, hybrid) |
| Vector DBs | 4/4 (chromadb, pinecone, pgvector, vertex_ai) |
| Planning strategies | 3/3 (react, plan_and_execute, built_in) |
| Callback points | 7/7 (before/after model, tool, agent, on_error) |
| Streaming modes | 4/4 (text, audio, video, bidirectional) |
| Grounding | google_search + enterprise |
| Code exec | 3/3 languages (python, javascript, bash) |
| Trace backends | 3/4 (console, google_cloud_trace, langsmith) |
| Artifact storages | 3/3 (local, gcs, s3) |
| Deploy targets | 5/5 (docker_compose, cloud_run, gke, agent_runtime, custom) |
| A2A modes | expose (multi-agent) + consume |
| Model providers | 1 configurado (deepseek), 8 disponibles en enum |
| Edge types | 3/3 (direct, conditional, parallel) |
| CRUD operations | state edit/remove, agents edit/remove/detach, workflow remove-route/remove-interrupt, memory edit/remove, skills remove, callbacks edit/remove, env remove, model edit/list/remove |
