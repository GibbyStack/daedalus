---
type: Playbook
title: Capítulo 5 — Ejecución Paralela (Scatter-Gather)
description: Guía paso a paso validada en runtime del capítulo 5 del tutorial Daedalus (proyecto finanzas).
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: tutorial
    resource: "docs/tutorials/cap5.md (original validado en runtime; conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---
# Capítulo 5 — Ejecución Paralela (Scatter-Gather)

## Objetivo

Crear la app `finanzas-scatter` con un coordinator que divide la consulta y la envía en paralelo a 3 workers especializados. Un aggregator consolida los resultados. Patrón: Scatter-Gather / Fan-out Fan-in.

## Cambios en el compilador

El ADK generator fue actualizado para soportar ejecución paralela:

- **Fan-out**: edges `EdgeType.PARALLEL` se generan como `Edge(from_node=origin, to_node=dest)` con `route=None` — en ADK 2.6.2, múltiples edges sin route desde el mismo nodo se disparan **todos en paralelo** (asyncio tasks concurrentes).
- **Fan-in con JoinNode**: cuando un nodo recibe múltiples edges entrantes, el compilador inserta automáticamente un `JoinNode` que espera a que TODOS los predecessors completen y pasa `{nombre_worker: output}` como input al nodo siguiente. Sin el JoinNode, un LlmAgent con 3 entradas se ejecutaría 3 veces (una por cada predecessor).
- **state_schema**: cuando la app tiene state fields, se genera un modelo Pydantic tipado que valida las escrituras en `ctx.state` en runtime. ADK 2.6.2 no tiene reducers (el `output_key` sobrescribe); el reducer `append` declarado en `collected_results` se implementa de facto con la agregación del JoinNode.

### Verificación del compilador

| Requisito capítulo 5 | Estado |
|----------------------|--------|
| EdgeType.PARALLEL → fan-out en paralelo | ✓ implementado |
| Fan-in con JoinNode (espera todos los workers) | ✓ implementado |
| Sin `_route_dispatch` espurio cuando no hay condicionales | ✓ corregido |
| state_schema tipado con campos del state | ✓ implementado |
| Reducer `append` → agregación vía JoinNode | ✓ documentado (ADK no tiene reducers) |

---

## Pasos

### Paso 1: Crear la app

```bash
daedalus -p finanzas app create finanzas-scatter \
    --description "Consulta paralela de múltiples recursos financieros"
```

> **Salida esperada:** `✔ App 'finanzas-scatter' creada exitosamente.`

---

### Paso 2: Inicializar estado con campo de resultados

```bash
daedalus -p finanzas -a finanzas-scatter state init
```

```bash
daedalus -p finanzas -a finanzas-scatter state add collected_results \
    --type list --reducer append \
    --description "Resultados acumulados de los workers paralelos"
```

> **Salida esperada:** `✔ Campo 'collected_results' (list) agregado. Reducer: Añadir.`

---

### Paso 3: Crear el coordinator (orquestador)

```bash
daedalus -p finanzas -a finanzas-scatter agents create coordinator \
    --role coordinator --model deepseek-chat --preset deepseek \
    --prompt "Recibes una consulta financiera del usuario y la divides en subtareas independientes. No tienes herramientas — solo preparas las subconsultas para que los workers especializados las ejecuten en paralelo." \
    --description "Orquestador que distribuye trabajo en paralelo"
```

> **Salida esperada:** `✔ Agente 'coordinator' creado exitosamente.`

---

### Paso 4: Crear los 3 workers especializados (1 por recurso)

```bash
daedalus -p finanzas -a finanzas-scatter agents create wallet_expert \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Consultas las billeteras disponibles y respondes con el saldo y movimientos de cada una en formato estructurado." \
    --description "Experto en billeteras"
```

```bash
daedalus -p finanzas -a finanzas-scatter agents attach wallet_expert --tools finanzas_mcp
```

```bash
daedalus -p finanzas -a finanzas-scatter agents create loan_expert \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Consultas los préstamos activos y respondes con el estado, saldo pendiente y fecha de cada uno en formato estructurado." \
    --description "Experto en préstamos"
```

```bash
daedalus -p finanzas -a finanzas-scatter agents attach loan_expert --tools finanzas_mcp
```

```bash
daedalus -p finanzas -a finanzas-scatter agents create receivable_expert \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Consultas las cuentas por cobrar y respondes con los montos pendientes y clientes en formato estructurado." \
    --description "Experto en cuentas por cobrar"
```

```bash
daedalus -p finanzas -a finanzas-scatter agents attach receivable_expert --tools finanzas_mcp
```

> **Salida esperada:** `✔ Agente 'wallet_expert' creado exitosamente.` (y equivalentes para los otros dos)

---

### Paso 5: Crear el aggregator (consolidador)

```bash
daedalus -p finanzas -a finanzas-scatter agents create aggregator \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Recibes un diccionario con los resultados de los workers paralelos (clave = nombre del worker, valor = su respuesta). Produces un resumen financiero consolidado para el usuario: estado de billeteras, préstamos y cuentas por cobrar en una sola respuesta clara." \
    --description "Consolida resultados paralelos en una respuesta unificada"
```

> **Salida esperada:** `✔ Agente 'aggregator' creado exitosamente.`

---

### Paso 6: Fan-out — coordinator → 3 workers (edges paralelos)

```bash
daedalus -p finanzas -a finanzas-scatter workflow set-entry coordinator
```

```bash
daedalus -p finanzas -a finanzas-scatter workflow route coordinator \
    --to wallet_expert --type parallel \
    --description "Consultar billeteras en paralelo"
```

```bash
daedalus -p finanzas -a finanzas-scatter workflow route coordinator \
    --to loan_expert --type parallel \
    --description "Consultar préstamos en paralelo"
```

```bash
daedalus -p finanzas -a finanzas-scatter workflow route coordinator \
    --to receivable_expert --type parallel \
    --description "Consultar cuentas por cobrar en paralelo"
```

> **Salida esperada:** `✔ Ruta Paralela creada: coordinator -> wallet_expert.`

---

### Paso 7: Fan-in — workers → aggregator (edges directos)

```bash
daedalus -p finanzas -a finanzas-scatter workflow route wallet_expert \
    --to aggregator --description "Resultado de billeteras al aggregator"
```

```bash
daedalus -p finanzas -a finanzas-scatter workflow route loan_expert \
    --to aggregator --description "Resultado de préstamos al aggregator"
```

```bash
daedalus -p finanzas -a finanzas-scatter workflow route receivable_expert \
    --to aggregator --description "Resultado de cuentas por cobrar al aggregator"
```

> **Salida esperada:** `✔ Ruta Directa creada: wallet_expert -> aggregator.`

---

### Paso 8: Validar la arquitectura

```bash
daedalus -p finanzas -a finanzas-scatter validate
```

> **Salida esperada:** `✔ App válida — sin errores ni advertencias.`

---

### Paso 9: Compilar y ejecutar

```bash
daedalus -p finanzas -a finanzas-scatter build app
```

```bash
export DEEPSEEK_API_KEY=sk-tu-key-real
export TARGET_API_URL="https://hermesai-mcp.fly.dev"
daedalus -p finanzas -a finanzas-scatter run app
```

> Prueba en `http://localhost:8000`:
> - "Dame un panorama completo de mis finanzas" → los 3 workers consultan en paralelo y el aggregator consolida
> - "¿Cómo están mis préstamos?" → misma arquitectura, respuesta enfocada en préstamos

---

## Verificación

```bash
daedalus -p finanzas status -a finanzas-scatter
```

- 1 app `finanzas-scatter` con 5 agentes
- 3 edges paralelos (fan-out): coordinator → 3 workers
- 3 edges directos (fan-in): workers → aggregator
- State con campo `collected_results` (list, reducer append)
- Entry point: `coordinator`

### Código generado esperado

```python
from pydantic import BaseModel, Field
from google.adk.workflow import JoinNode, Workflow, START


class FinanzasScatterState(BaseModel):
    """Estado tipado del grafo de finanzas-scatter."""
    collected_results: list = Field(default_factory=list)


join_aggregator = JoinNode(name="join_aggregator")

root_agent = Workflow(
    name="finanzas_scatter_workflow",
    state_schema=FinanzasScatterState,
    edges=[
        (START, coordinator),
        Edge(from_node=coordinator, to_node=wallet_expert),
        Edge(from_node=coordinator, to_node=loan_expert),
        Edge(from_node=coordinator, to_node=receivable_expert),
        Edge(from_node=wallet_expert, to_node=join_aggregator),
        Edge(from_node=loan_expert, to_node=join_aggregator),
        Edge(from_node=receivable_expert, to_node=join_aggregator),
        (join_aggregator, aggregator),
    ],
)
```

---

> **Siguiente:** Capítulo 6 — Supervisor con Bucle de Estado (Stateful Loop)
