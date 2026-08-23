---
type: Playbook
title: Capítulo 4 — Pipeline Secuencial (Chain)
description: Guía paso a paso validada en runtime del capítulo 4 del tutorial Daedalus (proyecto finanzas).
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: tutorial
    resource: "docs/tutorials/cap4.md (original validado en runtime; conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---
# Capítulo 4 — Pipeline Secuencial (Chain)

## Objetivo

Crear una nueva app `finanzas-chain` con 3 agentes en topología lineal A→B→C. La salida de cada agente alimenta al siguiente. Patrón: Pipeline Secuencial.

## Cambios en el compilador

El ADK generator ya soportaba chains de edges directos desde el capítulo 3. Para el capítulo 4 se mejoró `_build_chain` con ordenamiento topológico de edges, asegurando que el chain se construye correctamente sin importar el orden en que se agreguen las rutas.

La generación produce un `Workflow` con un solo edge-tuple:
```python
root_agent = Workflow(
    name="finanzas_chain_workflow",
    edges=[
        (START, extractor, analyzer, reporter),
    ],
)
```

### Verificación del compilador

| Requisito capítulo 4 | Estado |
|----------------------|--------|
| Múltiples edges directos secuenciales en StateGraph | ✓ cubierto |
| Chain `(START, A, B, C)` en Workflow edges | ✓ cubierto |
| Ordenamiento topológico (edges en cualquier orden) | ✓ mejorado |
| Sin necesidad de state fields | ✓ válido |
| Sin necesidad de conditional routing | ✓ válido |
| Solo extractor con MCP tools, analyzer y reporter sin tools | ✓ cubierto |
| `root_agent = Workflow(...)` con name sanitizado | ✓ cubierto |

---

## Pasos

### Paso 1: Crear la app

```bash
daedalus -p finanzas app create finanzas-chain \
    --description "Pipeline de procesamiento financiero: extraer → analizar → reportar"
```

> **Salida esperada:** `✔ App 'finanzas-chain' creada exitosamente.`

---

### Paso 2: Crear el agente extractor (paso 1 del pipeline)

```bash
daedalus -p finanzas -a finanzas-chain agents create extractor \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Extraes datos financieros crudos desde las herramientas disponibles. Devuelves los datos en formato estructurado (JSON) con los campos: resource, items, timestamps. No analices ni interpretes — solo extrae y estructura." \
    --description "Extrae datos crudos de la API financiera"
```

> **Salida esperada:** `✔ Agente 'extractor' creado exitosamente.`

---

### Paso 3: Crear el agente analyzer (paso 2 del pipeline)

```bash
daedalus -p finanzas -a finanzas-chain agents create analyzer \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Analizas los datos financieros extraídos que recibes del paso anterior. Calculas totales, promedios, tendencias y detectas anomalías. Responde con un análisis estructurado que incluya: resumen de datos, cálculos realizados, patrones detectados y alertas si las hay." \
    --description "Analiza datos y detecta patrones"
```

> **Salida esperada:** `✔ Agente 'analyzer' creado exitosamente.`

---

### Paso 4: Crear el agente reporter (paso 3 del pipeline)

```bash
daedalus -p finanzas -a finanzas-chain agents create reporter \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Generas un reporte financiero claro y conciso a partir del análisis recibido. Incluyes: resumen ejecutivo, hallazgos clave, métricas destacadas y recomendaciones accionables. Usa formato Markdown para el reporte final." \
    --description "Genera el reporte financiero final"
```

> **Salida esperada:** `✔ Agente 'reporter' creado exitosamente.`

---

### Paso 5: Vincular herramientas MCP al extractor (solo él las necesita)

```bash
daedalus -p finanzas -a finanzas-chain agents attach extractor \
    --tools finanzas_mcp
```

> **Salida esperada:** `✔ Herramientas vinculadas al agente 'extractor'.`

---

### Paso 6: Configurar el pipeline secuencial

```bash
daedalus -p finanzas -a finanzas-chain workflow set-entry extractor
```

```bash
daedalus -p finanzas -a finanzas-chain workflow route extractor --to analyzer \
    --description "Paso 1→2: datos extraídos pasan al analizador"
```

```bash
daedalus -p finanzas -a finanzas-chain workflow route analyzer --to reporter \
    --description "Paso 2→3: análisis pasa al generador de reportes"
```

> **Salida esperada:** `✔ Ruta 'extractor → analyzer' registrada.`

---

### Paso 7: Validar la arquitectura

```bash
daedalus -p finanzas -a finanzas-chain validate
```

> **Salida esperada:** `✔ App válida — sin errores ni advertencias.`

---

### Paso 8: Compilar y ejecutar

```bash
daedalus -p finanzas -a finanzas-chain build app
```

```bash
export DEEPSEEK_API_KEY=sk-tu-key-real
export TARGET_API_URL="https://hermesai-mcp.fly.dev"
daedalus -p finanzas -a finanzas-chain run app
```

> Prueba en `http://localhost:8000`:
> - "Muéstrame todas las categorías" → extractor obtiene datos → analyzer los analiza → reporter genera el reporte
> - "Dime el estado de mis préstamos" → mismo pipeline para préstamos
> - "¿Cuánto tengo en mis billeteras?" → mismo pipeline para wallets

---

## Verificación

```bash
daedalus -p finanzas status -a finanzas-chain
```

- 1 app `finanzas-chain`
- 3 agentes: `extractor` (worker), `analyzer` (worker), `reporter` (worker)
- 2 edges directos: extractor→analyzer, analyzer→reporter
- Entry point: `extractor`
- Solo `extractor` tiene tools vinculadas (finanzas_mcp)
- Sin state fields (no necesita)

### Código generado esperado

```python
finanzas_chain_workflow = Workflow(
    name="finanzas_chain_workflow",
    edges=[
        (START, extractor, analyzer, reporter),
    ],
)

root_agent = finanzas_chain_workflow
```

---

> **Siguiente:** Capítulo 5 — Ejecución Paralela (Scatter-Gather)

