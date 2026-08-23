---
type: Playbook
title: Capítulo 8 — Persistencia de Sesiones y Contexto
description: Guía paso a paso validada en runtime del capítulo 8 del tutorial Daedalus (proyecto finanzas).
status: stable
generated:
  by: agent/pi
  at: 2026-08-23T23:35:13Z
verified:
  - by: human:carlos
    at: 2026-08-23T23:35:13Z
sources:
  - id: tutorial
    resource: "docs/tutorials/cap8.md (original validado en runtime; conservado en historial git)"
    author: human:carlos
    last_modified: 2026-08-21
  - id: adk
    resource: src/daedalus/compiler/adk_generator.py
    author: team:daedalus
    last_modified: 2026-08-19
---
# Capítulo 8 — Persistencia de Sesiones y Contexto

## Objetivo

Demos en `finanzas-assistant` de:

1. **Backends de sesión soportados por ADK 2.6.2**: `in_memory`, `sqlite` (con volumen para sobrevivir reinicios), `postgresql` y `cloud_sql` (misma URL de BD). `redis` y `firestore` **no existen** en ADK 2.6.2 — `validate` lo advierte.
2. **Contexto**: compresión de eventos y cache vía `App` de ADK (`EventsCompactionConfig` / `ContextCacheConfig`).

## Cambios en el compilador

- **`server.py`**: emite `session_service_uri` según `session.persistence`:
  - `in_memory` → `memory://`
  - `sqlite` → `sqlite:///data/sessions.db` (o `database_url` configurado)
  - `postgresql` / `cloud_sql` → `database_url`, con resolución de entorno si es `$VAR`
- **`agent.py`**: emite `app = App(name="agent_<slug>", root_agent=root_agent, ...)`:
  - `context.compress_enabled` → `EventsCompactionConfig` con los triggers configurados (par `token_threshold`+`event_retention_size` y/o par `compaction_interval`+`overlap_size`) y `LlmEventSummarizer` explícito (necesario con root `Workflow`, que no tiene `canonical_model` para el auto-summarizer de ADK)
  - `context.cache_enabled` → `ContextCacheConfig(ttl_seconds=<cache_ttl_minutes>*60)`
- **`docker-compose.yaml`**: con `persistence=sqlite` monta `./data:/app/data`.
- **`requirements.txt`**: con `postgresql`/`cloud_sql` inyecta `sqlalchemy>=2,<3` y `psycopg[binary]>=3` (extra `db` de ADK — no viene en el core de google-adk).
- **`validate`**: advierte que `redis`/`firestore` no tienen backend en ADK 2.6.2; error si `postgresql`/`cloud_sql` no definen `database_url`; valida los pares de trigger de compactación.

### Mapeo contexto daedalus → ADK

| Daedalus (`context config`) | ADK (`EventsCompactionConfig`) |
|-----------------------------|--------------------------------|
| `--token-threshold` | `token_threshold` (par con retention) |
| `--retention-events` | `event_retention_size` |
| `--compaction-interval` | `compaction_interval` (par sliding-window) |
| `--overlap-size` | `overlap_size` |
| `--summarizer` | `summarizer=LlmEventSummarizer(llm=<modelo del entry>)` |

> ADK exige pares completos: `token_threshold`+`event_retention_size` juntos, y
> `compaction_interval`+`overlap_size` juntos; al menos un par debe existir
> (`validate` lo comprueba). El summarizer lo genera el compilador con el modelo
> del entry point (`LiteLlm`); con modelos Gemini-string se omite (ADK lo
> auto-crea solo cuando el root es un `LlmAgent`).

### Verificación del compilador

| Requisito capítulo 8 | Estado |
|----------------------|--------|
| session.persistence → session_service_uri en server.py | ✓ implementado |
| URLs `$VAR` resueltas con os.environ en server.py | ✓ implementado |
| sqlite: volumen ./data:/app/data en compose | ✓ implementado |
| postgres/cloud_sql: sqlalchemy + psycopg en requirements | ✓ implementado |
| App wrapper con EventsCompactionConfig (triggers token + sliding) | ✓ implementado |
| LlmEventSummarizer explícito con modelo del entry | ✓ implementado |
| App wrapper con ContextCacheConfig (cache) | ✓ implementado |
| validate: warning redis/firestore no soportados | ✓ implementado |
| validate: error postgres/cloud_sql sin database_url | ✓ implementado |
| validate: pares de trigger de compactación | ✓ implementado |

---

## Demo 1 — SQLite con volumen (persistencia local)

### Paso 1: Configurar SQLite y compilar

```bash
daedalus -p finanzas -a finanzas-assistant session config \
    --persistence sqlite --database-url sqlite:///data/sessions.db
daedalus -p finanzas -a finanzas-assistant validate
daedalus -p finanzas -a finanzas-assistant build app
```

> El compose generado debe incluir:
> ```yaml
>     volumes:
>       - ./data:/app/data
> ```

### Paso 2: Probar que la sesión sobrevive al reinicio

```bash
export DEEPSEEK_API_KEY=sk-tu-key-real
export TARGET_API_URL="https://hermesai-mcp.fly.dev"
daedalus -p finanzas -a finanzas-assistant run app
```

1. En `http://localhost:8000` conversa un par de turnos (ej. "Calcula la cuota de un préstamo de 10000 a 12 meses con 12% anual").
2. Reinicia el contenedor **sin recrearlo**:

```bash
cd /Users/carlos/daedalus/projects/finanzas/build/app/finanzas-assistant
docker compose restart adk
```

3. Refresca la UI y abre la misma sesión: el historial debe seguir ahí.
4. El archivo de BD vive en `build/app/finanzas-assistant/data/sessions.db` — compruébalo:

```bash
ls -la /Users/carlos/daedalus/projects/finanzas/build/app/finanzas-assistant/data/
```

> `Ctrl+C` para detener el server antes de continuar.

---

## Demo 2 — PostgreSQL (producción)

### Paso 3: Levantar PostgreSQL local y configurar la app

```bash
docker run -d --name finanzas-postgres \
    -e POSTGRES_USER=finanzas -e POSTGRES_PASSWORD=finanzas -e POSTGRES_DB=finanzas \
    -p 5432:5432 postgres:16
```

```bash
daedalus -p finanzas env add DATABASE_URL --required \
    --description "URL de PostgreSQL para sesiones"
daedalus -p finanzas -a finanzas-assistant session config \
    --persistence postgresql --database-url '$DATABASE_URL' --dialect postgresql
```

### Paso 4: Compilar y probar

```bash
daedalus -p finanzas -a finanzas-assistant build app

export DEEPSEEK_API_KEY=sk-tu-key-real
export TARGET_API_URL="https://hermesai-mcp.fly.dev"
export DATABASE_URL="postgresql://finanzas:finanzas@host.docker.internal:5432/finanzas"
daedalus -p finanzas -a finanzas-assistant run app
```

> - **`host.docker.internal`**, no `localhost`: el postgres corre en el host y el
>   contenedor `adk` no lo ve en su propio `localhost`. (En Linux haría falta
>   `extra_hosts: host.docker.internal:host-gateway` en el compose.)
> - Con `postgresql`/`cloud_sql`, el `requirements.txt` generado incluye
>   `sqlalchemy>=2,<3` y `psycopg[binary]>=3` (el extra `db` de ADK + driver async).
>   El `server.py` generado normaliza la URL sola: `postgresql://...` →
>   `postgresql+psycopg://...` (SQLAlchemy exige driver async para
>   `create_async_engine`). Puedes exportar la URL con o sin `+psycopg`.
> - `run app` reconstruye la imagen con las dependencias nuevas.
> - `$DATABASE_URL` se resuelve en **runtime** dentro del contenedor (vía compose),
>   no en el build. Si el build genera `SESSION_SERVICE_URI = "memory://"` es porque
>   la app quedó en `in_memory` — vuelve a ejecutar el `session config` del Paso 3
>   antes del build. El resumen del build muestra la fila `Sesión:` con la config que tomó.
>
> Conversa en la UI y verifica que las filas aparecen en la BD:
>
> ```bash
> docker exec -it finanzas-postgres psql -U finanzas -d finanzas \
>     -c "SELECT id, user_id, update_time FROM sessions;"
> ```
>
> La sesión ahora sobrevive a recrear el contenedor de la app (la BD es externa).

---

## Demo 3 — Cloud SQL (GCP, mismo mecanismo)

### Paso 5: Nota de configuración

Cloud SQL usa el mismo backend `DatabaseSessionService` de ADK que PostgreSQL — solo cambia la URL (el build la normaliza a `postgresql+psycopg://` automáticamente):

```bash
daedalus -p finanzas -a finanzas-assistant session config \
    --persistence cloud_sql --database-url '$CLOUD_SQL_URL' --dialect postgresql
daedalus -p finanzas env add CLOUD_SQL_URL --required \
    --description "URL de Cloud SQL (postgresql://...)"
```

> Sin un proyecto GCP no se ejecuta aquí; el build y el código generado son idénticos
> al caso PostgreSQL (misma URL resuelta por entorno).

---

## Demo 4 — Redis / Firestore (no soportados por ADK 2.6.2)

### Paso 6: Verificar la advertencia de validate

```bash
daedalus -p finanzas -a finanzas-assistant session config \
    --persistence redis --redis-url '$REDIS_URL'
daedalus -p finanzas -a finanzas-assistant validate
```

> **Salida esperada:**
> `⚠ Persistencia de sesión 'redis' no soportada por ADK 2.6.2 (backends disponibles: in_memory, sqlite, postgresql, cloud_sql).`
>
> ADK 2.6.2 no tiene `RedisSessionService` ni `FirestoreSessionService` (su
> `DatabaseSessionService` es SQLAlchemy, y SQLAlchemy no tiene dialectos redis/firestore).
> Si se hace build igualmente, el server se genera sin `session_service_uri` (default local).

Vuelve a un backend válido antes de continuar:

```bash
daedalus -p finanzas -a finanzas-assistant session config --persistence in_memory
```

---

## Demo 5 — Contexto: compresión y cache

### Paso 7: Configurar compresión (trigger por tokens)

```bash
daedalus -p finanzas -a finanzas-assistant context config \
    --compress --token-threshold 40000 --retention-events 20
daedalus -p finanzas -a finanzas-assistant build app
```

> El contexto se configura **por app** (como la sesión). El `agent.py` generado ahora
> envuelve la app:
> ```python
> app = App(
>     name="agent_finanzas_assistant",
>     root_agent=root_agent,
>     events_compaction_config=EventsCompactionConfig(
>         token_threshold=40000,
>         event_retention_size=20,
>         summarizer=LlmEventSummarizer(
>             llm=LiteLlm(model="deepseek/deepseek-chat"),
>         ),
>     ),
> )
> ```
> - Trigger por tokens: cuando el prompt supera `token_threshold`, ADK compacta los
>   eventos viejos conservando los últimos `event_retention_size` crudos.
> - El `summarizer` se emite **explícito** con el modelo del entry point: ADK lo
>   auto-crea solo para roots `LlmAgent`; con root `Workflow` (esta app) sin él la
>   compactación sería no-op silenciosa.
> - Alternativa sliding-window: `--compaction-interval 3 --overlap-size 1`
>   (compacta cada 3 invocaciones manteniendo solapamiento de 1). Pueden coexistir
>   ambos pares; `validate` exige al menos uno completo.

### Paso 8: Configurar cache de contexto

```bash
daedalus -p finanzas -a finanzas-assistant context config --cache --cache-ttl 60
daedalus -p finanzas -a finanzas-assistant build app
```

> Se agrega al wrapper:
> ```python
> app = App(
>     ...,
>     context_cache_config=ContextCacheConfig(
>         ttl_seconds=3600,
>     ),
> )
> ```
> ⚠️ El cache de contexto es feature de la API de **Gemini**; con LiteLlm/Deepseek el
> config queda inerte (no da error, tampoco cachea).

### Paso 9: Restaurar defaults de contexto

```bash
daedalus -p finanzas -a finanzas-assistant context config --no-compress
daedalus -p finanzas -a finanzas-assistant context config --no-cache
daedalus -p finanzas -a finanzas-assistant build app
```

---

## Verificación

```bash
daedalus -p finanzas status -a finanzas-assistant
```

- `Sesión: in_memory` (o el backend que hayas dejado activo)
- Sin compresión ni cache activos
- En `build/.../adk/server.py`: `SESSION_SERVICE_URI = "memory://"` (con in_memory)
- En `build/.../adk/agent_finanzas_assistant/agent.py`: `app = App(name="agent_finanzas_assistant", root_agent=root_agent)`

### Código generado esperado

`server.py` (con `in_memory`):

```python
import os
import uvicorn
from google.adk.cli.fast_api import get_fast_api_app

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))

SESSION_SERVICE_URI = "memory://"

app = get_fast_api_app(
    agents_dir=AGENT_DIR,
    allow_origins=["*"],
    web=True,
    session_service_uri=SESSION_SERVICE_URI,
)
```

`agent.py` (con compresión y cache):

```python
from google.adk.apps.app import App, EventsCompactionConfig
from google.adk.apps.llm_event_summarizer import LlmEventSummarizer
from google.adk.agents.context_cache_config import ContextCacheConfig

root_agent = Workflow(...)

app = App(
    name="agent_finanzas_assistant",
    root_agent=root_agent,
    events_compaction_config=EventsCompactionConfig(
        token_threshold=40000,
        event_retention_size=20,
        summarizer=LlmEventSummarizer(
            llm=LiteLlm(model="deepseek/deepseek-chat"),
        ),
    ),
    context_cache_config=ContextCacheConfig(
        ttl_seconds=3600,
    ),
)
```

---

> **Siguiente:** Capítulo 9 — Memoria y RAG
