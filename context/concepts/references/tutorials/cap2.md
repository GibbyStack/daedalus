---
type: Playbook
title: Capítulo 2 — App simple con 1 agente
description: Guía paso a paso validada en runtime del capítulo 2 del tutorial Daedalus (proyecto finanzas).
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: tutorial
    resource: "docs/tutorials/cap2.md (original validado en runtime; conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---
# Capítulo 2 — App simple con 1 agente

## Objetivo

Crear la primera app `finanzas-assistant`, definir un agente worker con Deepseek, vincular la herramienta MCP, configurar el entry point y compilar/ejecutar con Docker Compose. Patrón más básico: agente único.

## Cambios necesarios en el compilador

**Ninguno.** El ADK generator ya soporta generación de `LlmAgent` con LiteLlm (deepseek), `MCPToolset` con `StreamableHTTPConnectionParams`, `server.py` con `get_fast_api_app`, y `docker-compose.yaml` con 2 servicios (mcp + adk).

---

## Pasos

### Paso 1: Crear la app

```bash
daedalus -p finanzas app create finanzas-assistant \
    --description "Asistente financiero personal con acceso a la API HermesAI"
```

> **Salida esperada:**
> ```
> ✔ App 'finanzas-assistant' creada en .daedalus/apps/finanzas-assistant.json
> ✔ Registrada en .daedalus/project.json
> ```

Verificamos:

```bash
daedalus -p finanzas app list
```

> **Salida esperada:** `finanzas-assistant` en la lista.

---

### Paso 2: Crear el agente asistente

```bash
daedalus -p finanzas -a finanzas-assistant agents create assistant \
    --role worker \
    --model deepseek-chat \
    --preset deepseek \
    --prompt "Eres un asistente financiero personal. Tienes acceso a una API de finanzas que te permite consultar categorías, billeteras, préstamos y cuentas por cobrar. Responde siempre en español, con claridad y enfocado en ayudar al usuario a entender sus finanzas." \
    --description "Asistente financiero principal — consulta categorías, wallets, loans y receivables"
```

> **Salida esperada:** `✔ Agente 'assistant' (worker) creado.`

---

### Paso 3: Vincular la herramienta MCP al agente

```bash
daedalus -p finanzas -a finanzas-assistant agents attach assistant \
    --tools finanzas_mcp
```

> **Salida esperada:** `✔ Tool 'finanzas_mcp' vinculada.`

---

### Paso 4: Configurar el entry point del workflow

```bash
daedalus -p finanzas -a finanzas-assistant workflow set-entry assistant
```

> **Salida esperada:** `✔ Nodo de entrada configurado: 'assistant'.`

---

### Paso 5: Validar la arquitectura

```bash
daedalus -p finanzas -a finanzas-assistant validate
```

> **Salida esperada:** `✔ App válida — sin errores ni advertencias.`

---

### Paso 6: Compilar la app

```bash
daedalus -p finanzas -a finanzas-assistant build app
```

> **Salida esperada:**
> ```
> Compilando 'finanzas-assistant'...
>   ✔ MCP server 'finanzas_mcp' generado (N bytes)
>   ✔ ADK agents.py generado (N bytes)
>   ✔ ADK main.py generado (N bytes)
>   ✔ docker-compose.yaml generado
>   Target:                 google-adk
>   Agentes:                1
>   Entry point:            assistant
>   Edges:                  0
>   MCP servers generados:  1
> ✔ Build completado para 'finanzas-assistant'.
> ```

---

### Paso 7: Ejecutar la app

```bash
export DEEPSEEK_API_KEY=sk.................
export TARGET_API_URL="https://hermesai-mcp.fly.dev"
daedalus -p finanzas -a finanzas-assistant run app
```

> El comando construye las imágenes Docker y levanta los contenedores (MCP + ADK).
> Abre `http://localhost:8000` para probar la app.
> Presiona `Ctrl+C` para detener.

---

## Verificación del capítulo 2

```bash
daedalus -p finanzas status -a finanzas-assistant
```

- 1 app `finanzas-assistant`
- 1 agente `assistant` (worker, deepseek-chat, preset=deepseek, tools=finanzas_mcp)
- Entry point: `assistant`
- 0 edges
- App funcional en `http://localhost:8000`

---

> **Siguiente:** Capítulo 3 — Workflow multi-agente con enrutamiento condicional
