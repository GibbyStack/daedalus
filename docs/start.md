## ¿Qué es Daedalus?

**Daedalus** es una plataforma de *Agent-Infrastructure-as-Code (AaC)* diseñada para abstraer, orquestar y compilar arquitecturas complejas de inteligencia artificial. Actúa como el puente entre la conceptualización de flujos de IA y su despliegue en producción.

En lugar de programar manualmente grafos direccionales, nodos de decisión y servidores de herramientas, los desarrolladores utilizan Daedalus (a través de su CLI interactiva) para diseñar el estado global, la memoria, el enrutamiento y las integraciones de API (vía OpenAPI). Daedalus toma esta representación abstracta y compila automáticamente código nativo y modular listo para ejecutarse en frameworks de la industria (comenzando con Google ADK) junto con servidores de herramientas estandarizados bajo el Model Context Protocol (MCP).

---

## Fases de Desarrollo a Gran Escala

Para que el desarrollo no se desborde, el proyecto debe seguir una evolución donde cada capa sirva de cimiento para la siguiente.

### Fase 1: Definición del Lenguaje (Daedalus Architecture Language)

Antes de escribir un solo comando, necesitas definir la estructura de datos que vivirá en las entrañas de la herramienta.

* Diseño del esquema universal (JSON Schema / YAML) que representará cualquier arquitectura (estado, memoria, nodos, aristas, tools).
* Definición estricta de cómo se serializan los agentes coordinadores vs. los agentes trabajadores (workers).
* Creación del modelo de datos para el estado interno (`.daedalus.state.json`).

### Fase 2: CLI Core y Administración de Estado

Construcción de la interfaz de terminal interactiva que manipulará el estado definido en la Fase 1 sin generar código final todavía.

* Implementación de comandos base: `init`, `status`, `env`.
* Implementación de los comandos de diseño: `agents create`, `workflow route`, `state add`, `session config`.
* **Definición de Escenarios de Prueba (DX - Developer Experience):** Diseñar sobre papel 3 o 4 "historias de usuario" de principio a fin. Por ejemplo:
* *Escenario A:* Usuario crea un agente simple que consulta una API.
* *Escenario B:* Usuario crea un router que delega a dos sub-agentes compartiendo un estado global.
* *Escenario C:* Usuario crea un flujo con *Human-in-the-Loop* y memoria persistente en PostgreSQL.



### Fase 3: Compilador de Tools y Model Context Protocol (MCP)

El primer motor de traducción física. Aquí Daedalus empieza a interactuar con el mundo exterior.

* Implementación del comando `tools import --source openapi.json`.
* Desarrollo del motor que parsea el OpenAPI y extrae las rutas seleccionadas.
* Construcción del **Generador MCP**: Código que toma esas rutas y emite un servidor FastMCP dockerizado en la carpeta de *build*, aislando completamente la lógica de las APIs del framework del agente.

### Fase 4: Compilador de Google ADK (Workflows)

El motor de traducción de la arquitectura cognitiva.

* Mapeo de la representación interna de Daedalus hacia las primitivas nativas de Google ADK.
* Generador de *Nodes*: Escritura automatizada de las clases de agentes (`agent.py`) inyectando el System Prompt, el perfil del LLM y la conexión al cliente MCP generado en la Fase 3.
* Generador de *Edges y State*: Traducción del grafo de Daedalus al `workflow.py`, escribiendo las clases de Estado tipadas y configurando los *checkpointers* para la memoria.

### Fase 5: Compilación de Flujos y Pruebas End-to-End

Cierre del ciclo validando que la abstracción realmente se traduce en sistemas funcionales.

* Ejecución real de los escenarios diseñados en la Fase 2 a través del comando `build --target google-adk`.
* Levantamiento de la infraestructura generada (Docker + Código Python/TS) para verificar que los agentes rutean correctamente, recuerdan el contexto y consumen el MCP sin errores.
* Implementación del comando `test run` para simular la arquitectura desde la terminal antes de compilarla (modo *dry-run* cognitivo).

---
