---
type: Playbook
title: Capítulo 6 — Supervisor con Bucle de Estado (Stateful Loop)
description: Guía paso a paso validada en runtime del capítulo 6 del tutorial Daedalus (proyecto finanzas).
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: tutorial
    resource: "docs/tutorials/cap6.md (original validado en runtime; conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---
# Capítulo 6 — Supervisor con Bucle de Estado (Stateful Loop)

## Objetivo

Crear la app `finanzas-supervisor` con un supervisor que coordina workers en un bucle iterativo hasta cumplir el objetivo. Combina state con planificación ReAct. Patrón: Supervisor (Stateful Loop).

## Cambios en el compilador

- **Comparaciones tipadas en `_route_dispatch`**: el dispatch ahora mira el tipo del campo de state declarado. Para `bool` genera `is False` / `is True` (antes comparaba todo como strings). Para `int`/`float` genera comparación numérica.
- **`output_schema` tipado**: los agentes con `output_key` hacia un campo bool/int/float reciben `output_schema=bool|int|float`. ADK coercea la respuesta del modelo ("false" → `False`) antes de escribirla al state, garantizando que `state_schema` (tipado) valide.
- **`_end_node` terminal**: cuando un edge condicional no tiene ruta directa de fallback, el compilador genera un nodo terminal `_end_node` (FunctionNode) como `DEFAULT_ROUTE`. Esto permite cerrar bucles: cuando la condición deja de cumplirse, el workflow termina con el output del último nodo.
- **Cap de iteraciones**: el grafo tiene `max_iterations` (default 10). Si la app declara el campo `iterations` (int) en el state, `_route_dispatch` lo incrementa en cada pasada y fuerza la salida del loop al llegar al límite — aunque `goal_completed` siga false. Configurable con `workflow max-iterations N`.
- **Planning**: `react` y `plan_and_execute` generan `PlanReActPlanner()` en los agentes coordinator. `built_in` genera `BuiltInPlanner(thinking_config=...)`, que usa el mecanismo de thinking nativo del modelo — **requiere un modelo que lo soporte** (Gemini 2.5; Deepseek fallaría en runtime), por eso este capítulo crea un preset `gemini` y cambia el modelo del supervisor para la demo.
- **Bug fix**: `DEFAULT_ROUTE` ya no se genera como string literal (crash al importar) cuando el origen condicional no tiene fallback directo.

### Verificación del compilador

| Requisito capítulo 6 | Estado |
|----------------------|--------|
| Loop-back conditional (ciclo vía edge enrutado) | ✓ implementado |
| Comparación tipada bool en dispatch | ✓ implementado |
| output_schema bool con coerción "false"→False | ✓ implementado |
| Nodo terminal `_end_node` para cerrar el loop | ✓ implementado |
| State int/bool con defaults | ✓ implementado |
| Planner react/plan_and_execute → PlanReActPlanner | ✓ implementado |
| Planner built_in → BuiltInPlanner (thinking nativo Gemini) | ✓ implementado |
| Cap de iteraciones del loop (max_iterations, default 10) | ✓ implementado |

---

## Pasos

### Paso 1: Crear la app

```bash
daedalus -p finanzas app create finanzas-supervisor \
    --description "Supervisor iterativo que coordina workers hasta cumplir el objetivo"
```

> **Salida esperada:** `✔ App 'finanzas-supervisor' creada exitosamente.`

---

### Paso 2: State con condición de salida del loop

```bash
daedalus -p finanzas -a finanzas-supervisor state init
```

```bash
daedalus -p finanzas -a finanzas-supervisor state add goal_completed \
    --type bool --reducer overwrite --default false
```

```bash
daedalus -p finanzas -a finanzas-supervisor state add iterations \
    --type int --reducer overwrite --default 0
```

> **Salida esperada:** `✔ Campo 'goal_completed' (bool) agregado. Reducer: Sobrescribir.`

> **Nota:** el campo `iterations` es la red de seguridad del loop — `_route_dispatch` lo incrementa en cada pasada y el grafo tiene `max_iterations` (default 10). Al llegar al límite, el loop termina aunque el objetivo no se haya completado.

---

### Paso 3: Crear el supervisor

```bash
daedalus -p finanzas -a finanzas-supervisor agents create supervisor \
    --role coordinator --model deepseek-chat --preset deepseek \
    --prompt "Eres el supervisor de un pipeline de análisis financiero. Coordinas a los workers data_fetcher (obtiene datos de la API) y data_analyst (analiza y decide si el objetivo está completo). No tienes herramientas directas — defines qué información necesita cada worker para cumplir el objetivo del usuario." \
    --description "Supervisor con bucle iterativo"
```

> **Salida esperada:** `✔ Agente 'supervisor' creado exitosamente.`

---

### Paso 4: Crear los workers

```bash
daedalus -p finanzas -a finanzas-supervisor agents create data_fetcher \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Obtienes datos financieros de la API según lo solicitado por el supervisor. Devuelves los datos crudos estructurados." \
    --description "Obtiene datos de la API"
```

```bash
daedalus -p finanzas -a finanzas-supervisor agents attach data_fetcher --tools finanzas_mcp
```

```bash
daedalus -p finanzas -a finanzas-supervisor agents create data_analyst \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Analizas los datos obtenidos y decides si el objetivo del usuario está completo. Responde EXACTAMENTE con una sola palabra: 'true' si el análisis está completo y puede entregarse el resultado final, o 'false' si necesitas que el supervisor obtenga más datos." \
    --description "Analiza datos y evalúa completitud"
```

> El prompt del analyst es estricto: responde solo `true`/`false`. El compilador le pondrá `output_schema=bool` y `output_key="goal_completed"`, así ADK coercea la respuesta a un bool real en el state.

---

### Paso 5: Configurar el workflow con loop

```bash
daedalus -p finanzas -a finanzas-supervisor workflow set-entry supervisor
```

```bash
daedalus -p finanzas -a finanzas-supervisor workflow route supervisor \
    --to data_fetcher --description "Supervisor delega obtención de datos"
```

```bash
daedalus -p finanzas -a finanzas-supervisor workflow route data_fetcher \
    --to data_analyst --description "Datos crudos pasan a análisis"
```

```bash
daedalus -p finanzas -a finanzas-supervisor workflow route data_analyst \
    --to supervisor \
    --condition-field goal_completed \
    --condition-operator equals \
    --condition-value false \
    --description "Si no se cumplió el objetivo, volver al supervisor para otra iteración"
```

> **Salida esperada:** `✔ Ruta Condicional creada: data_analyst -> supervisor (cuando goal_completed equals false).`

---

### Paso 5b: Configurar el máximo de iteraciones del loop

El grafo tiene `max_iterations=10` por defecto. Para este capítulo lo bajamos a 5 para ver la red de seguridad en acción:

```bash
daedalus -p finanzas -a finanzas-supervisor workflow max-iterations 5
```

> **Salida esperada:** `✔ Máximo de iteraciones del loop: 5.`

> El límite controla cuántas pasadas hace el loop como máximo. Si el analyst no responde `true` antes de la pasada 5, el workflow termina igualmente (evita bucles infinitos como el de 13 iteraciones observado en pruebas).

---

### Paso 6: Configurar planificación ReAct

```bash
daedalus -p finanzas -a finanzas-supervisor planning config \
    --enabled --strategy react --max-steps 10
```

> **Salida esperada:** `✔ Planificación habilitada (react, max 10 pasos, sin reflexión).`

---

### Paso 7: Validar la arquitectura

```bash
daedalus -p finanzas -a finanzas-supervisor validate
```

> **Salida esperada:** `✔ App válida — sin errores ni advertencias.`

---

### Paso 8: Compilar y ejecutar

```bash
daedalus -p finanzas -a finanzas-supervisor build app
```

```bash
export DEEPSEEK_API_KEY=sk-tu-key-real
export TARGET_API_URL="https://hermesai-mcp.fly.dev"
daedalus -p finanzas -a finanzas-supervisor run app
```

> Prueba en `http://localhost:8000`:
> - "Analiza mis finanzas" → el supervisor itera: fetch → analyze → (¿incompleto?) → supervisor → ... hasta que el analyst responde `true` y el loop termina

---

### Paso 9: Probar estrategias de planificación

```bash
# plan_and_execute también genera PlanReActPlanner (el planner multi-paso de ADK 2.6.2)
daedalus -p finanzas -a finanzas-supervisor planning config \
    --enabled --strategy plan_and_execute --max-steps 20
daedalus -p finanzas -a finanzas-supervisor build app
```

```bash
# built_in usa el thinking nativo del modelo → requiere Gemini
# 1. Crear preset Gemini
daedalus -p finanzas model preset gemini \
    --provider gemini --model-name gemini-2.5-flash \
    --temperature 0.2 --max-tokens 2048

# 2. Cambiar el modelo del supervisor a Gemini
daedalus -p finanzas -a finanzas-supervisor agents edit supervisor \
    --model gemini-2.5-flash --preset gemini

# 3. Registrar la API key de Gemini
daedalus -p finanzas env add GEMINI_API_KEY --required \
    --description "API key de Google AI Studio"

# 4. Configurar built_in y compilar
daedalus -p finanzas -a finanzas-supervisor planning config \
    --enabled --strategy built_in
daedalus -p finanzas -a finanzas-supervisor build app
```

```bash
# Ejecutar con la clave de Gemini
export GEMINI_API_KEY=sk-tu-key-gemini
daedalus -p finanzas -a finanzas-supervisor run app
```

```bash
# Volver a react con Deepseek
daedalus -p finanzas -a finanzas-supervisor agents edit supervisor \
    --model deepseek-chat --preset deepseek
daedalus -p finanzas -a finanzas-supervisor planning config \
    --enabled --strategy react --max-steps 10
daedalus -p finanzas -a finanzas-supervisor build app
```

> Nota: `BuiltInPlanner` aplica `thinking_config` al request del modelo. Deepseek no soporta thinking nativo — por eso la demo usa el preset `gemini` (vía SDK nativo de Google, lee `GEMINI_API_KEY`).

---

## Verificación

```bash
daedalus -p finanzas status -a finanzas-supervisor
```

- 1 app `finanzas-supervisor` con 3 agentes y loop
- State con `bool` e `int` (defaults false/0)
- 2 edges directos + 1 condicional (loop-back)
- Entry point: `supervisor`
- Planning react habilitado
- `max_iterations=5` configurado

### Código generado esperado

```python
from google.adk.planners.plan_re_act_planner import PlanReActPlanner
from google.adk.events import Event
# ...

class FinanzasSupervisorState(BaseModel):
    """Estado tipado del grafo de finanzas-supervisor."""
    goal_completed: bool = Field(default=False)
    iterations: int = Field(default=0)

data_analyst = LlmAgent(
    ...,
    output_key="goal_completed",
    output_schema=bool,
)

supervisor = LlmAgent(
    ...,
    planner=PlanReActPlanner(),
)


def _route_dispatch(ctx, node_input):
    """Dispatch based on state fields."""
    iterations = int(ctx.state.get("iterations") or 0) + 1
    ctx.state["iterations"] = iterations
    if ctx.state.get("goal_completed") is False and iterations < 5:
        return Event(route="false")
    return Event(route="default", output=node_input)


def _end_node(ctx, node_input):
    """Nodo terminal del workflow."""
    return node_input


root_agent = Workflow(
    name="finanzas_supervisor_workflow",
    state_schema=FinanzasSupervisorState,
    edges=[
        (START, supervisor, data_fetcher, data_analyst, _route_dispatch),
        (_route_dispatch,
            {
                "false": supervisor,
                DEFAULT_ROUTE: _end_node,
            },
        ),
    ],
)
```

---

> **Siguiente:** Capítulo 7 — Agent-as-a-Tool y Skills
