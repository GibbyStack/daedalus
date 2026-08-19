# DevX Guide — Tutorial progresivo

12 capítulos que evolucionan múltiples apps en el proyecto `finanzas`, cubriendo todos los patrones de arquitectura y variantes de configuración del [cookbook](../cookbook.md).

Plan detallado con todos los comandos en [docs/tutorials/plan.md](tutorials/plan.md).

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
