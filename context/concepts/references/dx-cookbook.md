---
type: Reference
title: Guía DX y cookbook de patrones ADK
description: Índice de los 12 capítulos DX (apps, patrón y features por capítulo) y patrones de arquitectura multi-agente con Google ADK.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: dx
    resource: "docs/dx-guide.md + docs/cookbook.md (originales en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---
# DevX Guide — Tutorial progresivo

12 capítulos que evolucionan múltiples apps en el proyecto `finanzas`, cubriendo todos los patrones de arquitectura y variantes de configuración del [cookbook](/concepts/references/dx-cookbook.md).

Plan detallado con todos los comandos en [plan de tutoriales](/concepts/references/tutorials/plan.md).

---

## Capítulos

| Cap | Apps | Patrón principal | Features nuevas |
|-----|------|-----------------|----------------|
| 1 | — | — | Workspace, proyecto, modelo, tools MCP |
| 2 | `finanzas-assistant` | Single Agent | App, agente worker, MCP attach |
| 3 | `finanzas-assistant` | Router + Delegator | State, coordinator, conditional edges |
| 4 | `finanzas-chain` | Chain / Pipeline | Pipeline secuencial A→B→C |
| 5 | `finanzas-scatter` | Scatter-Gather | Fan-out paralelo, state list+append |
| 6 | `finanzas-supervisor` | Stateful Loop | Loop iterativo, 4 planning strategies |
| 7 | `finanzas-assistant` | Agent-as-a-Tool | Skills, sub-agentes, agents edit |
| 8 | `finanzas-assistant` | — | 6 session backends, context compress/cache |
| 9 | Todas | — | 3 memory types × 4 Vector DBs |
| 10 | `finanzas-assistant` | — | 7 callbacks, guardrails, HITL interrupts |
| 11 | `finanzas-assistant` | — | Streaming, grounding, code exec, eval, trace, artifacts |
| 12 | `finanzas-assistant` + `finanzas-consumer` | A2A Network | A2A expose/consume, deploy targets, CRUD cleanup |

# Google ADK Cookbook: Arquitecturas y Capacidades Multi-Agente

Este repositorio es una colección exhaustiva de patrones de diseño, arquitecturas multi-agente y capacidades avanzadas implementadas con Google Agent Development Kit (ADK) 2.x, LiteLLM (para soporte de DeepSeek/OpenAI/etc.) y FastAPI.

---

## 🏗️ 1. Patrones de Arquitectura (Multi-Agent Patterns)

Esta sección cubre las diferentes formas de orquestar y conectar agentes, desde tuberías simples hasta redes autónomas.

### 1.1 Ejecución Lineal y Concurrente
*   **Secuencial (Chain / Pipeline):** La salida del Agente A se convierte en la entrada estricta del Agente B. Ideal para flujos de procesamiento de datos (ej. Extraer -> Traducir -> Resumir).
*   **Paralela (Scatter-Gather / Fan-out Fan-in):** Un orquestador divide una tarea en subtareas independientes, ejecuta múltiples agentes de forma simultánea y consolida los resultados en una única respuesta final (ej. Investigar 3 fuentes distintas al mismo tiempo).

### 1.2 Delegación y Enrutamiento
*   **Enrutador Simple (Router):** Un agente "clasificador" lee el prompt inicial y decide a qué ruta o flujo estándar enviarlo (ej. Soporte Técnico vs. Ventas).
*   **Orquestador de Expertos (Stateless Delegator):** Un agente principal recibe la solicitud, determina qué sub-agente especialista es el indicado, le transfiere el control y devuelve la respuesta del especialista al usuario. No hay bucles ni manejo de estado a largo plazo.
*   **Agente como Herramienta (Agent-as-a-Tool):** El agente principal expone a otros agentes completos dentro de su array de `tools`. En lugar de llamar a una función de Python, el LLM decide "usar la herramienta X", lo que despierta a un sub-agente para resolver una subtarea y devolver el resultado como string al agente principal.

### 1.3 Sistemas Autónomos y Complejos
*   **Coordinador (Supervisor / Stateful Loop):** Un agente maestro (supervisor) mantiene el estado global y un plan de acción. Llama a diversos sub-agentes en un bucle iterativo, evalúa continuamente si el objetivo final se ha cumplido y decide el siguiente paso hasta terminar.
*   **Red de Agentes (Agent-to-Agent / A2A):** Agentes independientes que interactúan directamente entre sí, sin un orquestador central, a menudo en simulaciones, debates o negociaciones estructuradas.

---

## 🧠 2. Gestión de Contexto y Memoria

Estrategias para persistir el historial de la conversación y optimizar el consumo de tokens.

### 2.1 Backend de Persistencia (Session Services)
*   **Local / In-Memory:** Uso de `InMemorySessionService`. Rápido y volátil, ideal para pruebas unitarias.
*   **Relacional de Archivo (SQLite):** Uso de `sqlite+aiosqlite` para persistencia local en un solo nodo.
*   **Relacional Escalable (PostgreSQL):** Configuración para despliegues en producción (ej. Cloud Run) donde múltiples instancias necesitan acceder al mismo historial de sesiones concurrentemente.
*   **Memoria Semántica (Vector Databases):** Almacenamiento de historiales o documentos como embeddings, recuperando información por similitud semántica en lugar de orden cronológico estricto.

### 2.2 Optimización de Tokens (Context Management)
*   **Context Compression:** Técnicas algorítmicas para truncar historiales, eliminar mensajes antiguos o usar un LLM más pequeño para mantener un "Summary Buffer" (resumen rodante) del contexto.
*   **Model Context Caching:** Implementación de las capacidades nativas de los LLMs para "congelar" prompts de sistema extensos o documentos masivos, pagando el costo de lectura una sola vez y reduciendo la latencia en turnos subsecuentes.

---

## ⚙️ 3. Capacidades de Ejecución e Interacción

Módulos inyectables en el ciclo de vida del agente para extender sus habilidades.

*   **Skills / Tools:** Integración de funciones Python (vía decorador `@tool`) y herramientas externas (como MCP - Model Context Protocol) para dar al agente capacidades de lectura/escritura en el mundo real.
*   **Code-Exec (Code Execution):** Creación de un entorno de ejecución seguro (sandbox) que permite al agente generar, ejecutar y validar código Python en tiempo real para resolver problemas matemáticos o de transformación de datos.
*   **Artifacts:** Devolución de estructuras de datos complejas (JSON, CSV, componentes de UI) de forma nativa, más allá de la simple generación de texto.
*   **Streaming:** Configuración de FastAPI con `StreamingResponse` para emitir la respuesta del agente token por token a la interfaz del usuario.
*   **State Management:** Manejo de un estado estructurado (diccionarios o modelos de Pydantic) que vive durante el ciclo de vida de la ejecución para compartir variables entre herramientas o pasos.
*   **Planning:** Técnicas de razonamiento (como Chain-of-Thought previo a la ejecución) donde el agente genera un plan explícito antes de interactuar con las herramientas.
*   **Callbacks:** Hooks del ciclo de vida (on_agent_start, on_tool_start, on_llm_end) para interceptar eventos y ejecutar lógica personalizada en momentos clave de la ejecución.

---

## 🛡️ 4. Control, Calidad y Observabilidad

Garantizar que el agente opere de manera segura, medible y precisa.

*   **Guardrails:** Interceptores de entrada/salida. Validaciones para asegurar que el input no contiene inyecciones de prompt o que el output cumple estrictamente con el esquema Pydantic requerido sin alucinaciones estructurales.
*   **Trace / Observability:** Integración de telemetría para registrar la latencia, el uso de tokens y el árbol de ejecución (la cadena de pensamiento y el uso de herramientas) para depuración y análisis (ej. OpenTelemetry).
*   **Grounding (RAG):** Técnicas de Retrieval-Augmented Generation para anclar las respuestas del agente a bases de conocimiento específicas (documentos de la empresa), reduciendo alucinaciones drásticamente.
*   **Evaluation:** Scripts y frameworks automatizados para medir la precisión de las respuestas del agente frente a un "Golden Dataset" antes de desplegar una nueva versión a producción.
