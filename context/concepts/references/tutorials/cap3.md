---
type: Playbook
title: Capítulo 3 — Workflow multi-agente con enrutamiento condicional
description: Guía paso a paso validada en runtime del capítulo 3 del tutorial Daedalus (proyecto finanzas).
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: tutorial
    resource: "docs/tutorials/cap3.md (original validado en runtime; conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---
# Capítulo 3 — Workflow multi-agente con enrutamiento condicional

## Objetivo

Evolucionar `finanzas-assistant` de 1 agente a 3 agentes con state del grafo, coordinator router y worker especializado con edges condicionales. Patrones: Router + Stateless Delegator.

## Cambios en el compilador

El ADK generator fue actualizado para soportar:

- **StateGraph con Workflow**: `from google.adk.workflow import Workflow, Edge, START, DEFAULT_ROUTE`
- **Routing map**: edges condicionales se generan como `{"value": target_agent, DEFAULT_ROUTE: fallback}`
- **`_route_dispatch`**: función node que lee el state y retorna la ruta
- **`output_key`**: el router almacena su output en `ctx.state["resource_type"]` vía `output_key`

La generación produce código compatible con ADK 2.6.2 `Workflow` API.

---

## Pasos

### Paso 1: Inicializar el estado y agregar campos

```bash
daedalus -p finanzas -a finanzas-assistant state init
```

```bash
daedalus -p finanzas -a finanzas-assistant state add resource_type \
    --type str --reducer overwrite
```

```bash
daedalus -p finanzas -a finanzas-assistant state add current_action \
    --type str --reducer overwrite
```

> **Salida esperada:** `✔ Campo 'resource_type' (str) agregado. Reducer: Sobrescribir.`

---

### Paso 2: Crear el router (coordinator)

```bash
daedalus -p finanzas -a finanzas-assistant agents create router \
    --role coordinator \
    --model deepseek-chat \
    --preset deepseek \
    --prompt "Analiza el mensaje del usuario y determina a qué recurso financiero se refiere. Responde EXACTAMENTE con una sola palabra: 'categories', 'wallets', 'loans', o 'receivables'. No respondas con frases, solo la palabra." \
    --description "Router que analiza la intención y deriva al especialista correcto"
```

> El prompt es específico: el router debe responder solo con la palabra clave. El compilador usará `output_key="resource_type"` para almacenar ese output en el state del grafo.

---

### Paso 3: Crear el category_manager (worker)

```bash
daedalus -p finanzas -a finanzas-assistant agents create category_manager \
    --role worker \
    --model deepseek-chat \
    --preset deepseek \
    --prompt "Eres el especialista en categorías financieras. Puedes listar, crear, actualizar y eliminar categorías usando las herramientas disponibles. Siempre confirma al usuario la operación realizada." \
    --description "Especialista en categorías — CRUD completo con la API"
```

---

### Paso 4: Vincular herramientas al worker

```bash
daedalus -p finanzas -a finanzas-assistant agents attach category_manager \
    --tools finanzas_mcp
```

---

### Paso 5: Cambiar el entry point al router

```bash
daedalus -p finanzas -a finanzas-assistant workflow set-entry router
```

---

### Paso 6: Edge condicional — router → category_manager

```bash
daedalus -p finanzas -a finanzas-assistant workflow route router \
    --to category_manager \
    --condition-field resource_type \
    --condition-operator equals \
    --condition-value categories \
    --description "Si resource_type=categories, derivar al especialista"
```

---

### Paso 7: Edge directo — router → assistant (fallback)

```bash
daedalus -p finanzas -a finanzas-assistant workflow route router \
    --to assistant \
    --description "Ruta por defecto para consultas generales"
```

---

### Paso 8: Validar la arquitectura

```bash
daedalus -p finanzas -a finanzas-assistant validate
```

> **Salida esperada:** `✔ App válida — sin errores ni advertencias.`

---

### Paso 9: Compilar y ejecutar

```bash
daedalus -p finanzas -a finanzas-assistant build app
```

```bash
export DEEPSEEK_API_KEY=sk-tu-key-real
export TARGET_API_URL="https://hermesai-mcp.fly.dev"
daedalus -p finanzas -a finanzas-assistant run app
```

> Prueba en `http://localhost:8000`:
> - "Muéstrame las categorías" → debería enrutar a category_manager
> - "Dime mis billeteras" → debería enrutar al assistant (fallback)

---

## Verificación

```bash
daedalus -p finanzas status -a finanzas-assistant
```

- 3 agentes: `router` (coordinator), `category_manager` (worker), `assistant` (worker)
- 2 state fields: `resource_type`, `current_action`
- 2 edges: 1 condicional + 1 directo
- Entry point: `router`
- Router con `output_key="resource_type"`

### Código generado esperado

```python
def _route_dispatch(ctx):
    """Dispatch based on state fields."""
    if ctx.state.get("resource_type") == "categories":
        return "categories"
    return "default"

root_agent = Workflow(
    name="finanzas_assistant_workflow",
    edges=[
        (START, router, _route_dispatch),
        (_route_dispatch,
            {
                "categories": category_manager,
                DEFAULT_ROUTE: assistant,
            },
        ),
    ],
)
```

---

> **Siguiente:** Capítulo 4 — Pipeline Secuencial (Chain)
