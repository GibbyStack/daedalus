import shutil

import click
from rich.console import Console
from rich.table import Table

from daedalus.cli.context import cli_context
from daedalus.compiler.adk_generator import generate_adk_app
from daedalus.compiler.mcp_generator import generate_mcp_server_from_tool_set
from daedalus.schema.session import SessionPersistence
from daedalus.schema.tools import MCPMode, ToolSet
from daedalus.serialization import load_apps_for_project

console = Console()


@click.group(invoke_without_command=True)
@click.pass_context
def build(ctx: click.Context):
    """Compila el proyecto a código nativo."""
    if ctx.invoked_subcommand is None:
        console.print("[yellow]⚠[/] Usa un subcomando: build app, build mcp")
        project = cli_context.project
        if project.apps:
            console.print(f"   Apps disponibles: {', '.join(project.apps)}")
        tool_names = [ts.name for ts in project.tool_sets if ts.source == "openapi"]
        if tool_names:
            console.print(f"   MCP tool sets: {', '.join(tool_names)}")


@build.command("app")
@click.option("--name", "-n", "app_name", default=None, help="Nombre de la app a compilar")
@click.option("--all", "all_apps", is_flag=True, help="Compilar todas las apps del proyecto")
def build_app(app_name: str | None, all_apps: bool):
    """Compila una o todas las apps del proyecto."""
    project = cli_context.project
    project_dir = cli_context.project_dir

    if all_apps:
        apps_to_build = project.apps
    elif app_name:
        if app_name not in project.apps:
            console.print(f"[red]✖[/] App '{app_name}' no encontrada. Apps disponibles: {', '.join(project.apps)}")
            return
        apps_to_build = [app_name]
    elif cli_context.app_name:
        apps_to_build = [cli_context.app_name]
    else:
        console.print("[yellow]⚠[/] Especifica una app con --name/-n, --all, o usa -a global.")
        console.print(f"   Apps disponibles: {', '.join(project.apps) if project.apps else 'ninguna'}")
        return

    apps = load_apps_for_project(project_dir)

    for name in apps_to_build:
        app_data = apps[name]
        build_dir = project_dir / "build" / "app" / name
        mcp_dir = build_dir / "mcp"
        mcp_dir.mkdir(parents=True, exist_ok=True)

        console.print(f"\n[bold]Compilando '{name}'...[/]")

        agent_tool_names: set[str] = set()
        for agent in app_data.agents:
            agent_tool_names.update(agent.tools)

        mcp_tool_sets = _get_mcp_tool_sets(project, agent_tool_names)
        n_mcp = _build_mcp_servers(mcp_tool_sets, mcp_dir, project_dir)

        adk_dir = build_dir / "adk"
        adk_dir.mkdir(parents=True, exist_ok=True)
        try:
            adk_files = generate_adk_app(app_data, project)
        except ValueError as exc:
            console.print(f"[red]✖[/] Error compilando '{name}': {exc}")
            return
        for file_path, content in adk_files:
            full_path = adk_dir / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content)

        skill_names: set[str] = set()
        for agent in app_data.agents:
            skill_names.update(agent.skills)
        for skill_name in sorted(skill_names):
            src_skill_dir = project_dir / "skills" / skill_name
            if not src_skill_dir.is_dir():
                console.print(f"  [yellow]⚠[/] Directorio del skill '{skill_name}' no encontrado en el proyecto.")
                continue
            agent_slug = app_data.name.replace("-", "_")
            dest_skill_dir = adk_dir / f"agent_{agent_slug}" / "skills" / skill_name
            if dest_skill_dir.exists():
                shutil.rmtree(dest_skill_dir)
            shutil.copytree(src_skill_dir, dest_skill_dir)
            console.print(f"  [dim]Skill '{skill_name}' copiado al build.[/]")

        (adk_dir / "requirements.txt").write_text(_build_requirements(app_data))
        _build_adk_dockerfile(adk_dir)
        console.print(f"  [green]✔[/] ADK generado ({len(adk_files)} archivos)")

        _build_unified_compose(build_dir, mcp_tool_sets, project, name, app_data)
        console.print("  [green]✔[/] docker-compose.yaml generado")

        table = Table(show_header=False, box=None)
        table.add_column(style="dim")
        table.add_column()
        table.add_row("  Target:", app_data.target)
        table.add_row("  Agentes:", str(len(app_data.agents)))
        table.add_row("  Entry point:", app_data.workflow.entry_point or "no definido")
        table.add_row("  Edges:", str(len(app_data.workflow.edges)))
        table.add_row("  Sesión:", _session_summary(app_data))
        table.add_row("  Contexto:", _context_summary(app_data))
        table.add_row("  MCP servers generados:", str(n_mcp))
        table.add_row("  Output:", str(build_dir))
        console.print(table)

        console.print(f"[green]✔[/] Build completado para '{name}'.")

    console.print(f"\n[green]✔[/] Build de {len(apps_to_build)} app(s) completado.")


@build.command("mcp")
@click.argument("name")
@click.option("--port", "-p", type=int, default=None, help="Puerto del servidor MCP")
def build_mcp(name: str, port: int | None):
    """Compila solo el servidor MCP de un tool set."""
    project = cli_context.project
    project_dir = cli_context.project_dir

    ts = project.get_tool_set(name)
    if not ts:
        console.print(f"[red]✖[/] Tool set '{name}' no encontrado. Usa 'tools list' para ver los disponibles.")
        return

    if ts.source != "openapi":
        console.print(f"[red]✖[/] '{name}' no es un tool set OpenAPI (source={ts.source.value}).")
        return

    if not ts.endpoints:
        console.print(f"[yellow]⚠[/] '{name}' no tiene endpoints seleccionados. Re-impórtalo con 'tools import'.")
        return

    if port is not None:
        ts.docker_port = port

    build_dir = project_dir / "build" / "mcp"
    mcp_dir = build_dir / ts.name
    mcp_dir.mkdir(parents=True, exist_ok=True)

    console.print(f"\n[bold]Compilando MCP '{name}'...[/]")

    try:
        output = generate_mcp_server_from_tool_set(ts, project_dir)
    except FileNotFoundError as e:
        console.print(f"  [red]✖[/] {e}")
        return
    except Exception as e:
        console.print(f"  [red]✖[/] {e}")
        return

    (mcp_dir / "server.py").write_text(output.server_py.content)
    (mcp_dir / "requirements.txt").write_text(output.requirements_txt.content)
    console.print(f"  [green]✔[/] server.py ({len(output.server_py.content)} bytes)")

    exposer_port = ts.docker_port or 8080
    dockerfile = f"""FROM python:3.11-slim
WORKDIR /app
COPY server.py /app/
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE {exposer_port}
CMD ["python", "server.py"]
"""
    (mcp_dir / "Dockerfile").write_text(dockerfile)
    console.print(f"  [green]✔[/] Dockerfile (puerto {exposer_port})")
    console.print("  [green]✔[/] requirements.txt")

    env_vars: list[str] = []
    for ev in project.environment:
        env_vars.append(f"{ev.key}=${{{ev.key}:-}}")
    if ts.target_api_url:
        if ts.target_api_url.startswith("$"):
            env_key = ts.target_api_url[1:]
            env_vars.append(f"{env_key}=${{{env_key}:-}}")
        else:
            env_vars.append(f"TARGET_API_URL={ts.target_api_url}")

    env_block = "\n".join(f"      {v}" for v in env_vars) if env_vars else "      {}"

    compose = f"""services:
  {ts.name}:
    build:
      context: .
    ports:
      - "{exposer_port}:{exposer_port}"
    environment:
{env_block}
    restart: unless-stopped
"""
    (mcp_dir / "docker-compose.yaml").write_text(compose)
    console.print("  [green]✔[/] docker-compose.yaml")

    console.print(f"\n[green]✔[/] MCP server '{name}' compilado.")
    console.print(f"[dim]  Output: {mcp_dir}[/]")
    console.print(f"[dim]  Ejecutar: daedalus run mcp {name}[/]")


def _get_mcp_tool_sets(project, agent_tool_names: set[str]) -> list[ToolSet]:
    result: list[ToolSet] = []
    for ts in project.tool_sets:
        if ts.source != "openapi":
            continue
        if ts.mode == MCPMode.DOCKER:
            if ts.name in agent_tool_names:
                result.append(ts)
    return result


def _build_mcp_servers(tool_sets: list[ToolSet], mcp_dir, project_dir) -> int:
    generated = 0
    for ts in tool_sets:
        try:
            output = generate_mcp_server_from_tool_set(ts, project_dir)
        except FileNotFoundError as e:
            console.print(f"  [yellow]⚠[/] {ts.name}: {e}")
            continue
        except Exception as e:
            console.print(f"  [red]✖[/] {ts.name}: {e}")
            continue

        server_dir = mcp_dir / ts.name
        server_dir.mkdir(parents=True, exist_ok=True)

        (server_dir / "server.py").write_text(output.server_py.content)
        (server_dir / "requirements.txt").write_text(output.requirements_txt.content)

        exposer_port = ts.docker_port or 8080
        dockerfile = f"""FROM python:3.11-slim
WORKDIR /app
COPY server.py /app/
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE {exposer_port}
CMD ["python", "server.py"]
"""
        (server_dir / "Dockerfile").write_text(dockerfile)

        console.print(f"  [green]✔[/] MCP server '{ts.name}' generado ({len(output.server_py.content)} bytes)")
        generated += 1

    return generated


def _build_compose_services(tool_sets: list[ToolSet], project, build_dir) -> str:
    services: list[str] = []
    env_lines = [f'      {ev.key}: "${{{ev.key}:-}}"' for ev in project.environment]

    for idx, ts in enumerate(tool_sets):
        port = ts.docker_port or (8080 + idx)
        service_env = list(env_lines)

        if ts.target_api_url:
            if ts.target_api_url.startswith("$"):
                env_var = ts.target_api_url[1:]
                env_line = f'      {env_var}: "${{{env_var}:-}}"'
                if env_line not in service_env:
                    service_env.append(env_line)

        service = f"""  {ts.name}:
    build:
      context: ./mcp/{ts.name}
    ports:
      - "{port}:{port}"
    environment:
{chr(10).join(service_env) or '      {}'}
    networks:
      - daedalus-app
    restart: unless-stopped"""
        services.append(service)

    return "\n".join(services)


def _build_adk_dockerfile(adk_dir) -> None:
    dockerfile = """FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["python", "server.py"]
"""
    (adk_dir / "Dockerfile").write_text(dockerfile)


def _build_requirements(app_data) -> str:
    lines = [
        "google-adk==2.6.2",
        "google-adk[mcp]",
        "litellm==1.95.0",
        "fastapi==0.141.1",
        "uvicorn==0.52.1",
    ]
    if app_data.session.persistence in (
        SessionPersistence.POSTGRESQL,
        SessionPersistence.CLOUD_SQL,
    ):
        lines.extend(
            [
                "sqlalchemy>=2,<3",
                "psycopg[binary]>=3",
            ]
        )
    return "\n".join(lines) + "\n"


def _session_summary(app_data) -> str:
    session = app_data.session
    persistence = session.persistence.value
    if persistence in ("postgresql", "cloud_sql") and session.database_url:
        return f"{persistence} ({session.database_url})"
    return persistence


def _context_summary(app_data) -> str:
    ctx_cfg = app_data.context
    if ctx_cfg is None:
        return "sin contexto"
    parts = []
    if ctx_cfg.compress_enabled:
        triggers = []
        if ctx_cfg.has_token_trigger():
            triggers.append(
                f"token_threshold={ctx_cfg.token_threshold}/ret={ctx_cfg.event_retention_size}"
            )
        if ctx_cfg.has_sliding_trigger():
            triggers.append(
                f"interval={ctx_cfg.compaction_interval}/overlap={ctx_cfg.overlap_size}"
            )
        trigger_str = " + ".join(triggers) or "sin trigger"
        parts.append(
            f"compresión({trigger_str}, summarizer={'on' if ctx_cfg.summarizer_enabled else 'off'})"
        )
    else:
        parts.append("sin compresión")
    if ctx_cfg.cache_enabled:
        parts.append(f"cache(ttl={ctx_cfg.cache_ttl_minutes}m)")
    return ", ".join(parts)


def _build_unified_compose(
    build_dir, tool_sets: list[ToolSet], project, app_name: str, app_data=None
) -> None:
    mcp_services = _build_compose_services(tool_sets, project, build_dir)

    env_lines = [f'      {ev.key}: "${{{ev.key}:-}}"' for ev in project.environment]
    adk_env = list(env_lines)
    for tool_set in tool_sets:
        if tool_set.target_api_url and tool_set.target_api_url.startswith("$"):
            env_key = tool_set.target_api_url[1:]
            env_line = f'      {env_key}: "${{{env_key}:-}}"'
            if env_line not in adk_env:
                adk_env.append(env_line)

    adk_volumes = ""
    if app_data is not None and app_data.session.persistence.value == "sqlite":
        adk_volumes = (
            "    volumes:\n"
            "      - ./data:/app/data\n"
        )

    depends = "      []"
    if tool_sets:
        depends = "\n".join(f"      - {ts.name}" for ts in tool_sets)

    compose = f"""services:
{mcp_services}
  adk:
    build:
      context: ./adk
    ports:
      - "8000:8080"
{adk_volumes}    environment:
{chr(10).join(adk_env) or '      {}'}
    networks:
      - daedalus-app
    depends_on:
{depends}
    restart: unless-stopped

networks:
  daedalus-app:
    driver: bridge
"""
    (build_dir / "docker-compose.yaml").write_text(compose)


__all__ = ["build"]
