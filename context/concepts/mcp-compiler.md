---
type: Code Module
title: Compilador de Tools y MCP
description: Parser OpenAPI (OAS 3.1 + Swagger 2.0), generador de servidores FastMCP dockerizados y generador Docker/Compose desde tool_sets del proyecto.
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:26:06Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:31:19Z
sources:
  - id: roadmap
    resource: /concepts/references/docs-map.md
    author: human:carlos
    last_modified: 2026-08-23
  - id: parser
    resource: src/daedalus/compiler/openapi_parser.py
    author: team:daedalus
    last_modified: 2026-08-19
  - id: mcp
    resource: src/daedalus/compiler/mcp_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
  - id: docker
    resource: src/daedalus/compiler/docker_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---

# Compilador de Tools y MCP

Fase 3 (completada): traduce los `tool_sets` del proyecto en servidores MCP
dockerizados funcionales[^roadmap]. Tres motores en `src/daedalus/compiler/`.

## 1. Parser OpenAPI — `openapi_parser.py`

| Aspecto | Detalle |
|---|---|
| Formatos | OAS 3.1 (JSON) + Swagger 2.0 (JSON) |
| Salida | `list[EndpointInfo]` (paths, métodos, operationId, params query/path/header, requestBody schema, responses) |
| Ref resolution | `_resolve_schema_ref` + `_extract_body_properties` para bodies |
| Tipos | `_extract_type` → tipo Python por schema JSON |
| Dato | `display_label`: `GET /v1/telemetry/{id} (getTelemetry)` — usado por el selector |

## 2. Generador FastMCP — `mcp_generator.py`

- Emite `server.py`: instancia `FastMCP("{tool_set.name}")`, un `@mcp.tool()`
  por endpoint, `httpx.AsyncClient(timeout=30.0)` a `target_api_url`[^mcp].
- Mapeo: path param → argumento de función; query → opcional; requestBody →
  dict; operationId → snake_case (con `_split_camel`).
- `asyncio.run(mcp.run_http_async(transport="streamable-http", allowed_origins=["*"]))`.
- `requirements.txt`: `fastmcp`, `httpx`.
- Funciones helper: `_to_snake_case`, `_sanitize_arg`, `_python_type`,
  `_format_body_args`, `_generate_tool_description`.

## 3. Generador Docker — `docker_generator.py`

- `Dockerfile` por tool set: `python:3.11-slim`, `CMD ["python", "server.py"]`.
- `docker-compose.mcp.yaml` unificado para `build app`; version "3.8".
- Mapeo de puertos desde `tool_set.docker_port` (default first 8080 para app).
- Env vars desde `project.environment[]` + `tool_set.target_api_url`
  (gotcha: `TARGET_API_URL` se duplicaba cuando estaba en ambos — corregido).

## Comandos

`tools import/list/show/mcp-config/remove`, `build mcp <name>`,
`run mcp <name>` [--docker], `build app -n <name>`
(`build/mcp/<toolset>/` + `build/<app>/mcp/`)[^roadmap].

```
build/mcp/<toolset>/        server.py · Dockerfile · requirements.txt · docker-compose.yaml
build/<app>/mcp/<toolset>/  server.py · Dockerfile · requirements.txt
build/<app>/                docker-compose.mcp.yaml
```

Cubierto por `tests/test_compiler_parser.py`, `test_compiler_mcp.py`,
`test_compiler_docker.py`.

[^roadmap]: /concepts/references/docs-map.md — Fase 3 detallada (3.1–3.5).
[^parser]: src/daedalus/compiler/openapi_parser.py — parser.
[^mcp]: src/daedalus/compiler/mcp_generator.py — generador FastMCP.
[^docker]: src/daedalus/compiler/docker_generator.py — generador Docker.