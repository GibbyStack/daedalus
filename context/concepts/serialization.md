---
type: Code Module
title: Serialización y validación de estado
description: loader.py y validator.py — carga/guardado de JSON del workspace en modelos Pydantic con validación, e inicialización de proyectos y apps.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:26:06Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:31:19Z
sources:
  - id: serial
    resource: src/daedalus/serialization
    author: team:daedalus
    last_modified: 2026-08-19
  - id: tests
    resource: tests/test_serialization.py
    author: team:daedalus
    last_modified: 2026-08-19
---

# Serialización y validación de estado

Paquete `src/daedalus/serialization/` — puente entre los archivos JSON de la
jerarquía y los modelos Pydantic de [schemas](/concepts/schemas.md).

## Componentes

| Módulo | Rol |
|---|---|
| `loader.py` | Cargar `workspace.json` / `project.json` / `apps/<app>.json` desde disco y validarlos contra los modelos; guardar de vuelta tras mutación |
| `validator.py` | Validaciones semánticas cruzadas (referencias entre modelos, enums, campos requeridos) |

## Responsabilidades clave

- **Solo JSON**: la capa de CLI muta objetos Pydantic y persiste JSON — nunca
  genera código (eso es del compilador)[^serial].
- **Inicialización**: `init_project` / `init_app` crean la estructura de
  carpetas y archivos iniciales de la jerarquía.
- **Integridad**: la validación en carga evita que el CLI opere sobre estado
  corrupto; errores de schema se reportan como tal.

Cubierto por `tests/test_serialization.py` en la suite de Fase 1[^tests].

[^serial]: src/daedalus/serialization — implementación.
[^tests]: tests/test_serialization.py — cobertura de carga/validación.