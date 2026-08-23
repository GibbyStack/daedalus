---
type: Playbook
title: Capítulo 1 — Workspace, proyecto, modelo y herramientas MCP
description: Guía paso a paso validada en runtime del capítulo 1 del tutorial Daedalus (proyecto finanzas).
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: tutorial
    resource: "docs/tutorials/cap1.md (original validado en runtime; conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---
# Capítulo 1 — Workspace, proyecto, modelo y herramientas MCP

## Objetivo

Inicializar el entorno de desarrollo, configurar Deepseek como LLM, importar herramientas desde la API HermesAI vía OpenAPI, y compilar/ejecutar el servidor MCP standalone.

## Cambios necesarios en el compilador

**Ninguno.** El MCP generator ya soporta parsing de OpenAPI 3.1, generación de tools tipadas con body properties, y Dockerfile con `python:3.11-slim`. No se requiere modificar `mcp_generator.py`, `openapi_parser.py`, ni `build.py`.

---

## Pasos

Ejecuta los comandos en orden. Cada paso incluye la salida esperada para validar.

### Paso 1: Limpiar el workspace

```bash
daedalus workspace list
```

Si hay proyectos de pruebas anteriores, elimínalos del registro:

```bash
daedalus workspace remove hermes
daedalus workspace remove solkos
```

Verifica que quedó limpio:

```bash
daedalus workspace list
```

> **Salida esperada:** `No hay proyectos registrados.`

---

### Paso 2: Inicializar el proyecto

```bash
daedalus init finanzas
```

> **Salida esperada:**
> ```
> ✔ Proyecto 'finanzas' inicializado en /Users/carlos/daedalus/projects/finanzas
> ✔ .daedalus/project.json generado
> ✔ Directorios creados: apps/, build/
> ✔ Registrado en ~/.daedalus/workspace.json
> ```

Verificamos:

```bash
daedalus -p finanzas status
```

> **Salida esperada:** proyecto `finanzas` con 0 apps, 0 presets, 0 tool sets.

---

### Paso 3: Configurar Deepseek como modelo

```bash
daedalus -p finanzas model preset deepseek \
    --provider deepseek \
    --model-name deepseek-chat \
    --temperature 0.2 \
    --max-tokens 2048
```

> **Salida esperada:** `✔ Model preset 'deepseek' creado (deepseek/deepseek-chat, temp=0.2).`

---

### Paso 4: Registrar variables de entorno del proyecto

Estas variables serán incluidas automáticamente en los `docker-compose.yaml` generados por `build`.

```bash
daedalus -p finanzas env add DEEPSEEK_API_KEY \
    --required --description "API key de Deepseek"
```

```bash
daedalus -p finanzas env add TARGET_API_URL \
    --description "URL base de la API HermesAI"
```

> **Salida esperada:** `✔ Variable de entorno 'DEEPSEEK_API_KEY' registrada (requerida).`

---

### Paso 5: Copiar el archivo OpenAPI al proyecto

```bash
mkdir -p /Users/carlos/daedalus/projects/finanzas/api-docs
cp /Users/carlos/Desktop/hermes.json \
    /Users/carlos/daedalus/projects/finanzas/api-docs/
```

---

### Paso 6: Importar herramientas desde OpenAPI

El comando lanza un checklist interactivo con los 47 endpoints de HermesAI. Navega con flechas, selecciona con `Espacio`, confirma con `Enter`.

Selecciona **solo estos 7 endpoints**:

```
GET     /categories                         List Categories
POST    /categories                         Create Category
PUT     /categories/{category_id}           Update Category
DELETE  /categories/{category_id}           Delete Category
GET     /wallets                            List Wallets
GET     /loans                              List Loans
GET     /receivables                        List Receivables
```

```bash
daedalus -p finanzas tools import \
    --source /Users/carlos/daedalus/projects/finanzas/api-docs/hermes.json \
    --name finanzas_mcp \
    --mode mcp \
    --docker-port 8080 \
    --api-url '$TARGET_API_URL'
```

> `$TARGET_API_URL` es la URL base de la API destino. Si no usas variable de entorno, pon la URL directamente (ej. `https://hermesai-mcp.fly.dev`).

> **Salida esperada:** `✔ Tool set 'finanzas_mcp' creado con 7 endpoints.`

---

### Paso 7: Verificar las herramientas

```bash
daedalus -p finanzas tools list
```

> **Salida esperada:** tabla con `finanzas_mcp`, source `openapi`, 7 endpoints.

```bash
daedalus -p finanzas tools show finanzas_mcp
```

> **Salida esperada:** detalle de los 7 endpoints seleccionados.

---

### Paso 8: Compilar el MCP standalone

```bash
daedalus -p finanzas build mcp finanzas_mcp
```

> **Salida esperada:**
> ```
> Compilando MCP 'finanzas_mcp'...
>   ✔ server.py (N bytes)
>   ✔ Dockerfile (puerto 8080)
>   ✔ requirements.txt
>   ✔ docker-compose.yaml
> ✔ MCP server 'finanzas_mcp' compilado.
> ```

---

### Paso 9: Ejecutar el MCP y verificar que arranca

```bash
export TARGET_API_URL="https://hermesai-mcp.fly.dev"
```

```bash
daedalus -p finanzas run mcp finanzas_mcp --docker --port 8080
```

> **Salida esperada:** el servidor MCP se levanta. Presiona `Ctrl+C` para detenerlo.

---

## Verificación del capítulo 1

Al terminar deberías tener:

```bash
daedalus -p finanzas status
```

- 1 proyecto `finanzas`
- 1 model preset `deepseek` (deepseek/deepseek-chat, temp=0.2)
- 1 tool set `finanzas_mcp` (7 endpoints, modo docker)
- MCP server compilado y funcional

Estructura generada:

```text
/Users/carlos/daedalus/projects/finanzas/
  api-docs/
    hermes.json
  .daedalus/
    project.json
  build/
    mcp/
      finanzas_mcp/
        server.py
        requirements.txt
        Dockerfile
        docker-compose.yaml
```

---

> **Siguiente:** Capítulo 2 — App simple con 1 agente
