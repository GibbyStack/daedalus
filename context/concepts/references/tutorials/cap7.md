---
type: Playbook
title: Capítulo 7 — Agent-as-a-Tool y Skills
description: Guía paso a paso validada en runtime del capítulo 7 del tutorial Daedalus (proyecto finanzas).
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: tutorial
    resource: "docs/tutorials/cap7.md (original validado en runtime; conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---
# Capítulo 7 — Agent-as-a-Tool y Skills

## Objetivo

Demos en tres apps separadas para observar cada mecanismo aislado:

1. **Skills Agent Skills (ADK)** en `finanzas-assistant`: crear skills a nivel proyecto con estructura real (`SKILL.md` con frontmatter + instrucciones Markdown), linkearlos a la app y vincularlos al agente `assistant`.
2. **Agent-as-a-Tool (caso AgentTool)** en `finanzas-agenttool`: app mínima con **un solo agente principal y una sola tool-que-es-agente** — `report_generator` expuesto como **AgentTool** (invocación pura, sin transferencia).
3. **Agent-as-a-Tool (caso sub_agent)** en `finanzas-subagent`: app mínima con **un solo agente principal y un sub-agente** — `budget_advisor` como **sub_agent** (transferencia de control).

## Cambios en el compilador

- **Skills**: por cada agente con skills se genera un `SkillToolset` propio cargado con `load_skill_from_dir`:
```python
SKILLS_DIR = Path(__file__).parent / "skills"
_skill_toolset_assistant = SkillToolset(
    skills=[
        load_skill_from_dir(SKILLS_DIR / "loan-calculator"),
        load_skill_from_dir(SKILLS_DIR / "budget-analyzer"),
    ],
)
```
  y se incluye en `tools=[...]`. `build app` copia los directorios `<proyecto>/skills/<nombre>/` al build.
- **AgentTool**: `agent.agent_tools` genera `AgentTool(agent=<var>)` dentro de `tools=[...]`.
- **sub_agents**: `agent.sub_agents` genera `sub_agents=[...]` (mecanismo de transferencia de ADK).
- **Orden topológico**: los agentes referenciados (sub-agentes o agent-tools) se emiten **antes** que sus padres en el módulo generado — evita `NameError` al importar.

### Verificación del compilador

| Requisito capítulo 7 | Estado |
|----------------------|--------|
| Skills a nivel proyecto con SKILL.md real (frontmatter + body) | ✓ implementado |
| SkillToolset por agente con load_skill_from_dir | ✓ implementado |
| Copy de directorios de skills al build | ✓ implementado |
| agent_tools → AgentTool(agent=...) en tools | ✓ implementado |
| sub_agents → sub_agents=[...] (transfer) | ✓ implementado |
| Orden topológico de emisión de agentes | ✓ implementado |
| validate: skills project→app→agent, agent_tools existen, sub/agent-tools alcanzables | ✓ implementado |

---

## Demo 1 — Skills

### Paso 1: Crear skills a nivel proyecto

Los skills se definen a nivel proyecto (sin `-a`). La CLI escribe el directorio con su `SKILL.md`:

```bash
daedalus -p finanzas skills add loan-calculator \
    --description "Calcula cuotas, intereses y amortización de préstamos" \
    --instructions "## Préstamos

Calcula cuotas con amortización francesa: cuota = P * i / (1 - (1+i)^-n).
- P = monto del préstamo
- i = tasa mensual (tasa anual / 12)
- n = número de cuotas

Devuelve siempre: cuota mensual, total pagado, total de intereses."
```

```bash
daedalus -p finanzas skills add currency-converter \
    --description "Convierte montos entre monedas usando tasa del día" \
    --instructions "## Conversión de monedas

Usa la tasa más reciente disponible. Indica claramente la tasa usada y la fecha."
```

```bash
daedalus -p finanzas skills add budget-analyzer \
    --description "Analiza presupuesto y sugiere optimizaciones de gasto" \
    --instructions "## Análisis de presupuesto

Categoriza gastos, detecta las 3 categorías con mayor desviación y sugiere ajustes."
```

> **Salida esperada:** `✔ Skill 'loan-calculator' agregado al proyecto.` + la ruta del SKILL.md

---

### Paso 2: Inspeccionar un SKILL.md generado

```bash
daedalus -p finanzas skills show loan-calculator
```

> Verás el frontmatter YAML (`name`, `description`) seguido del cuerpo Markdown.

---

### Paso 3: Linkear skills a la app

```bash
daedalus -p finanzas -a finanzas-assistant skills link loan-calculator
daedalus -p finanzas -a finanzas-assistant skills link currency-converter
daedalus -p finanzas -a finanzas-assistant skills link budget-analyzer
```

> **Salida esperada:** `✔ Skill 'loan-calculator' linkeado a la app 'finanzas-assistant'.`

---

### Paso 4: Vincular skills al agente assistant

```bash
daedalus -p finanzas -a finanzas-assistant agents attach assistant \
    --skills loan-calculator --skills currency-converter --skills budget-analyzer
```

> **Salida esperada:** `✔ Skill 'loan-calculator' vinculado.` (×3)

---

### Paso 5: Eliminar un skill innecesario (CRUD)

```bash
daedalus -p finanzas skills remove currency-converter -y
```

> **Salida esperada:** `✔ Skill 'currency-converter' eliminado del proyecto y desvinculado de todas las apps.`
> El directorio se borra y el agente queda desvinculado automáticamente.

---

### Paso 5.5: Validar y probar Demo 1 (checkpoint)

```bash
export DEEPSEEK_API_KEY=sk-tu-key-real
export TARGET_API_URL="https://hermesai-mcp.fly.dev"

daedalus -p finanzas -a finanzas-assistant validate
daedalus -p finanzas -a finanzas-assistant build app
daedalus -p finanzas -a finanzas-assistant run app
```

> - El build debe copiar solo `loan-calculator` y `budget-analyzer` (no `currency-converter`).
> - Prueba en `http://localhost:8000`: "Calcula la cuota de un préstamo de 10000 a 12 meses con 12% anual" → assistant usa el skill loan-calculator.
> - `Ctrl+C` para detener el server antes de continuar con la Demo 2.

---

## Demo 2 — Agent-as-a-Tool (2 casos, apps aisladas)

Cada mecanismo se demuestra en una app mínima propia: **un solo agente principal con
una sola tool-que-es-agente** — sin router, skills ni MCP de por medio, para observar
el comportamiento puro de cada mecanismo.

### Paso 6: Caso AgentTool — app `finanzas-agenttool`

```bash
daedalus -p finanzas app create finanzas-agenttool \
    -d "Demo: Agent-as-a-Tool (AgentTool — herramienta pura)"
```

```bash
daedalus -p finanzas -a finanzas-agenttool agents create main \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Eres un asistente financiero. Responde con claridad. Cuando el usuario pida un reporte financiero, usa la herramienta de reportes disponible." \
    --description "Asistente principal"
```

```bash
daedalus -p finanzas -a finanzas-agenttool agents create report_generator \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Generas reportes financieros consolidados a partir de la información proporcionada por el usuario o disponible en el contexto. Resume saldos, movimientos y tendencias en formato claro." \
    --description "Generador de reportes financieros"
```

```bash
daedalus -p finanzas -a finanzas-agenttool workflow set-entry main

# main invoca a report_generator como herramienta (sin transferencia)
daedalus -p finanzas -a finanzas-agenttool agents attach main \
    --agent-tools report_generator
```

> **Salida esperada:** `✔ Agente 'report_generator' expuesto como AgentTool.`

```bash
daedalus -p finanzas -a finanzas-agenttool validate
daedalus -p finanzas -a finanzas-agenttool build app

export DEEPSEEK_API_KEY=sk-tu-key-real
daedalus -p finanzas -a finanzas-agenttool run app
```

> Prueba en `http://localhost:8000`: "Genera un reporte de mis finanzas" → `main` invoca
> `report_generator` como tool (verás el tool call de AgentTool en el trace) y responde
> con el reporte generado por el sub-agente. `Ctrl+C` para detener el server.

---

### Paso 7: Caso sub_agent — app `finanzas-subagent`

```bash
daedalus -p finanzas app create finanzas-subagent \
    -d "Demo: sub-agentes (transferencia de control)"
```

```bash
daedalus -p finanzas -a finanzas-subagent agents create main \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Eres un asistente financiero. Si el usuario quiere optimizar su presupuesto, transfiere el control al asesor de presupuesto." \
    --description "Asistente principal"
```

```bash
daedalus -p finanzas -a finanzas-subagent agents create budget_advisor \
    --role worker --model deepseek-chat --preset deepseek \
    --prompt "Eres el asesor de presupuesto. Recibes el control de la conversación cuando el usuario quiere optimizar su presupuesto. Analizas gastos, sugieres recortes y respondes directamente al usuario." \
    --description "Asesor de presupuesto con transferencia"
```

```bash
daedalus -p finanzas -a finanzas-subagent workflow set-entry main

# main transfiere el control a budget_advisor cuando el tema es presupuesto
daedalus -p finanzas -a finanzas-subagent agents attach main \
    --sub-agents budget_advisor
```

> **Salida esperada:** `✔ Sub-agente 'budget_advisor' vinculado (transferencia de control).`

```bash
daedalus -p finanzas -a finanzas-subagent validate
daedalus -p finanzas -a finanzas-subagent build app

export DEEPSEEK_API_KEY=sk-tu-key-real
daedalus -p finanzas -a finanzas-subagent run app
```

> Prueba en `http://localhost:8000`: "Quiero optimizar mi presupuesto" → `main` transfiere
> el control y la respuesta proviene directamente de `budget_advisor` (transferencia).
> `Ctrl+C` para detener el server.

---

### Paso 8: Listar agentes y limpiar finanzas-assistant

```bash
daedalus -p finanzas -a finanzas-agenttool agents list
daedalus -p finanzas -a finanzas-subagent agents list
```

> `main` debe mostrar `agent-tools=report_generator` en `finanzas-agenttool` y
> `subs=budget_advisor` en `finanzas-subagent`.

Los agentes de la Demo 2 vivían en `finanzas-assistant` según la versión anterior del
tutorial. Si los creaste ahí, desvincúlalos para dejar la app solo con la Demo 1:

```bash
daedalus -p finanzas -a finanzas-assistant agents detach assistant \
    --agent-tools report_generator --sub-agents budget_advisor
daedalus -p finanzas -a finanzas-assistant agents remove report_generator -y
daedalus -p finanzas -a finanzas-assistant agents remove budget_advisor -y
```

> `finanzas-assistant` queda con 3 agentes (`router`, `category_manager`, `assistant`)
> y 2 skills — sin agent-tools ni sub-agentes.

---

### Paso 9: Validación final

```bash
daedalus -p finanzas status
```

> - `finanzas-assistant`: 3 agentes, 2 skills (loan-calculator + budget-analyzer).
> - `finanzas-agenttool`: 2 agentes, `main` con agent-tools=report_generator.
> - `finanzas-subagent`: 2 agentes, `main` con subs=budget_advisor.

---

## Verificación

```bash
daedalus -p finanzas status -a finanzas-assistant
daedalus -p finanzas status -a finanzas-agenttool
daedalus -p finanzas status -a finanzas-subagent
```

- `finanzas-assistant`: 3 agentes (`router`, `category_manager`, `assistant`); `assistant`: tools=finanzas_mcp, skills=loan-calculator+budget-analyzer
- `finanzas-agenttool`: 2 agentes (`main`, `report_generator`); `main`: agent-tools=report_generator
- `finanzas-subagent`: 2 agentes (`main`, `budget_advisor`); `main`: subs=budget_advisor
- 2 skills en el proyecto: `loan-calculator`, `budget-analyzer` (currency-converter eliminado)

### Código generado esperado

`finanzas-assistant` (Demo 1 — skills + workflow con ruteo):

```python
from pathlib import Path
from google.adk.skills import load_skill_from_dir
from google.adk.tools.skill_toolset import SkillToolset
from pydantic.fields import FieldInfo

SKILLS_DIR = Path(__file__).parent / "skills"

_skill_toolset_assistant = SkillToolset(
    skills=[
        load_skill_from_dir(SKILLS_DIR / "loan-calculator"),
        load_skill_from_dir(SKILLS_DIR / "budget-analyzer"),
    ],
)

assistant = LlmAgent(
    ...,
    mode="single_turn",
    tools=[_mcp_finanzas_mcp, _skill_toolset_assistant],
)

class FinanzasAssistantState(BaseModel):
    """Estado tipado del grafo de finanzas-assistant."""
    resource_type: str | None = None
    current_action: str | None = None

# ADK escribe esta clave al activar un skill; se declara en model_fields
# porque pydantic ≥2.12 no permite campos con underscore.
FinanzasAssistantState.model_fields["_adk_activated_skill_assistant"] = FieldInfo(annotation=list | None)

def _latest_user_message(ctx):
    """Latest user message from the session."""
    for event in reversed(ctx.session.events or []):
        if event.author == "user" and event.content and event.content.parts:
            text = "".join(p.text for p in event.content.parts if p.text)
            if text:
                return text
    return None

def _route_dispatch(ctx, node_input):
    """Dispatch based on state fields."""
    user_message = _latest_user_message(ctx)
    if ctx.state.get("resource_type") == "categories":
        return Event(route="categories", output=user_message)
    return Event(route="default", output=user_message)
```

> Los nodos del workflow (no entry point) se generan con `mode="single_turn"` (regla #8 de ADK):
> así reciben el `output` del nodo anterior como input. `_route_dispatch` propaga el mensaje
> real del usuario para que el agente ruteado no se quede solo con la salida del router.
> El historial de conversación vive en `session.events`, no en el state.

`finanzas-agenttool` (Demo 2a — AgentTool, sin workflow):

```python
from google.adk.tools.agent_tool import AgentTool

report_generator = LlmAgent(...)

main = LlmAgent(
    ...,
    tools=[AgentTool(agent=report_generator)],
)

root_agent = main
```

`finanzas-subagent` (Demo 2b — transferencia, sin workflow):

```python
budget_advisor = LlmAgent(...)

main = LlmAgent(
    ...,
    sub_agents=[budget_advisor],
)

root_agent = main
```

> En ambas apps el módulo no genera workflow (`root_agent = main`), ni state_schema ni
> `mode="single_turn"` — cada mecanismo se observa en su forma mínima.

---

> **Siguiente:** Capítulo 8 — Persistencia de Sesiones y Contexto
