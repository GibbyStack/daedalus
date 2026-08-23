---
type: Spec
title: Consolidar documentación en el bundle OKF y eliminar docs/
description: Migrar al bundle context/ la documentación con valor de referencia (comandos CLI, estado runtime, patrones DX), actualizar fuentes de los conceptos y borrar docs/ — el bundle pasa a ser la única memoria del proyecto.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: decision
    resource: decisión de human:carlos — "no necesitamos docs/, context sera la memoria principal"
    author: human:carlos
    last_modified: 2026-08-23
  - id: docs
    resource: docs/ (inventario)
    author: human:carlos
    last_modified: 2026-08-21
  - id: bundle
    resource: context/
    author: agent/pi
    last_modified: 2026-08-23
---

# Spec: Consolidar documentación en el bundle OKF y eliminar docs/

Revoca la cláusula "Fuera de alcance: reescribir la documentación existente en
`docs/` (no se toca)" del [spec de onboarding](/specs/okf-onboarding-daedalus.md).
Decisión del usuario: `docs/` no es necesaria; **`context/` es la memoria
principal del proyecto**[^decision].

Nada en `src/` ni `tests/` referencia `docs/` (verificado con grep)[^bundle].

## Qué se migra al bundle (referencias)

| Origen | Destino (`context/concepts/references/`) | Contenido |
|---|---|---|
| `docs/command.md` (762 l) | `cli-commands.md` | Referencia completa de comandos: sintaxis `daedalus [-p] [-a] <grupo> <cmd>`, jerarquía de flags, ejemplos por grupo |
| `docs/context.md` (189 l) | `runtime-state.md` | "Contexto para retomar": proyecto finanzas (workspace, 5 apps, stacks, configs), features del compilador y gotchas runtime cap1-8, pendientes (cap9 RAG, context reset, re-validar demos cap4-6) |
| `docs/dx-guide.md` (24 l) + `docs/cookbook.md` (63 l) | `dx-cookbook.md` | Índice de los 12 capítulos DX (apps, patrón, features por cap) + patrones de arquitectura multi-agente ADK (chain, scatter-gather, router, delegator, agent-as-a-tool, supervisor, A2A) |
| `docs/tutorials/cap1-8.md` (1941 l) | `tutorials/capN.md` (Playbook por capítulo) | **Conservados por decisión de human:carlos** — guías paso a paso validadas en runtime; frontmatter v0.2 añadida, links internos relativos ajustados al bundle |
| `docs/tutorials/plan.md` (1204 l) | `tutorials/plan.md` (Reference) | Plan detallado de tutoriales con todos los comandos |

## Qué NO se migra (ya sintetizado en concepts)

| Origen | Por qué se borra |
|---|---|
| `docs/PLAN.md`, `docs/ROADMAP.md`, `docs/start.md` | Sintetizado en daedalus-overview, hierarchy, schemas, cli-core, mcp-compiler, adk-compiler |

The remaining files in `docs/` are removed with `git rm -r docs`.

## Qué se actualiza

1. **`concepts/references/docs-map.md`** — quitar rutas `docs/...`, apuntar a
   los nuevos references del bundle, añadir el detalle de capítulos 1-12 DX.
2. **`sources[].resource` de conceptos** que referencian `docs/*`:
   - `daedalus-overview.md` (start.md, PLAN.md) → `/concepts/references/runtime-state.md` + libros… → apuntar a references del bundle
   - `hierarchy-workspace-project-app.md` (PLAN.md) → `runtime-state.md`
   - `schemas.md` (PLAN.md) → `src/daedalus/schema` (ya existe como fuente)
   - `cli-core.md` (PLAN.md) → `cli-commands.md`
   - `mcp-compiler.md` (ROADMAP.md) → `src/daedalus/compiler/*` (ya existen)
   - `adk-compiler.md` (context.md, ROADMAP.md) → `runtime-state.md`
   - `docs-map.md` (docs/) → `dx-cookbook.md` + bundle

   Al ser referencias **dentro del bundle**, el checker las acepta como
   bundle-relative y no quedan fuentes colgando a archivos borrados.
3. **`context/log.md`** — entradas de hoy (espec + migración + borrado).
4. **Tutoriales migrados**: cada `capN.md` y `plan.md` recibe frontmatter v0.2
   (`type: Playbook` los capítulos, `type: Reference` plan.md; `sources` + `generated`),
   y sus enlaces internos relativos (`../cookbook.md`, `../dx-guide.md`, rutas de
   comandos) se reescriben a referencias del bundle o se eliminan si apuntan a
   archivos borrados.

## Resultado final

```
docs/                          ← ELIMINADA (git rm -r docs)
context/
├── index.md                   ← hub actualizado (nuevos references)
├── log.md
├── specs/{okf-onboarding-daedalus, consolidate-docs}.md
└── concepts/
    ├── … (8 conceptos existentes, sources actualizados)
    └── references/
        ├── docs-map.md        ← actualizado
        ├── cli-commands.md    ← nuevo (migrado)
        ├── runtime-state.md   ← nuevo (migrado)
        ├── dx-cookbook.md     ← nuevo (migrado)
        └── tutorials/         ← conservados (cap1-8 + plan.md, con frontmatter)
```

## Criterios de aceptación

1. `docs/` eliminada de git (historial preserva el contenido).
2. Los 3 references migrados existen y son accesibles desde `index.md`.
3. `okf_check --bundle context` → 0 errores, 0 warnings.
4. `pytest` → suite verde (sin dependencias de código en docs/).
5. `ruff` → 0 errores.

## Fuera de alcance

- Editar/adicionar contenido de código (`src/`, `tests/`).
- Cambiar el historial de git (borrado normal, no reescritura).

## Riesgo

- **Conservado**: los tutoriales cap1-8 y plan.md se migran al bundle (no se
  pierde detalle). Lo que sí se elimina son PLAN/ROADMAP/start (sintetizados en
  concepts) — recuperables desde el historial de git si algún día se necesitan.

[^decision]: Decisión explícita de human:carlos (2026-08-23).
[^docs]: docs/ — inventario (4556 líneas totales).
[^bundle]: context/ — bundle OKF; verificación grep en src+tests sin resultados.