import os
import shlex
import subprocess
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel

from daedalus.cli.context import cli_context

console = Console()


@click.group(invoke_without_command=True)
@click.pass_context
def run(ctx: click.Context):
    """Ejecuta servidores compilados (MCP, apps)."""
    if ctx.invoked_subcommand is None:
        console.print("[yellow]⚠[/] Usa un subcomando: run mcp, run app")


@run.command("mcp")
@click.argument("name")
@click.option("--port", "-p", type=int, default=None, help="Puerto del servidor MCP")
@click.option("--env", "-e", "env_vars", multiple=True, help="Variables de entorno (KEY=VALUE)")
@click.option("--docker", "use_docker", is_flag=True, default=False, help="Ejecutar con Docker en lugar de local")
def run_mcp(name: str, port: int | None, env_vars: tuple[str, ...], use_docker: bool):
    """Ejecuta un servidor MCP compilado."""
    project = cli_context.project
    project_dir = cli_context.project_dir

    ts = project.get_tool_set(name)
    if not ts:
        console.print(f"[red]✖[/] Tool set '{name}' no encontrado.")
        return

    if ts.source != "openapi":
        console.print(f"[red]✖[/] '{name}' no es un tool set OpenAPI.")
        return

    build_dir = project_dir / "build" / "mcp" / ts.name
    server_py = build_dir / "server.py"

    if not server_py.exists():
        console.print(f"[yellow]⚠[/] No se encontró build para '{name}'.")
        console.print(f"   Ejecuta primero: [bold]daedalus build mcp {name}[/]")
        return

    effective_port = port or ts.docker_port or 8080

    env = os.environ.copy()
    for ev in project.environment:
        if ev.key not in env:
            env[ev.key] = ""
    if ts.target_api_url:
        if ts.target_api_url.startswith("$"):
            env_var = ts.target_api_url[1:]
            if env_var not in env:
                env[env_var] = ""
        else:
            env["TARGET_API_URL"] = ts.target_api_url

    for kv in env_vars:
        if "=" in kv:
            key, value = kv.split("=", 1)
            env[key] = value

    if use_docker:
        _run_docker(build_dir, ts.name, effective_port, env)
    else:
        _run_local(build_dir, ts.name, effective_port, env)


@run.command("app")
@click.argument("name", required=False, default=None)
@click.option("--env", "-e", "env_vars", multiple=True, help="Variables de entorno (KEY=VALUE)")
def run_app(name: str | None, env_vars: tuple[str, ...]):
    """Ejecuta una app compilada con Docker Compose."""
    project = cli_context.project
    project_dir = cli_context.project_dir

    app_name = name or cli_context.app_name
    if not app_name:
        console.print("[yellow]⚠[/] Especifica una app como argumento o usa -a global.")
        console.print(f"   Apps disponibles: {', '.join(project.apps) if project.apps else 'ninguna'}")
        return

    if app_name not in project.apps:
        console.print(f"[red]✖[/] App '{app_name}' no encontrada. Apps disponibles: {', '.join(project.apps)}")
        return

    build_dir = project_dir / "build" / "app" / app_name
    compose_file = build_dir / "docker-compose.yaml"

    if not compose_file.exists():
        console.print(f"[yellow]⚠[/] No se encontró build para '{app_name}'.")
        console.print(f"   Ejecuta primero: [bold]daedalus build app -n {app_name}[/]")
        return

    env = os.environ.copy()
    for kv in env_vars:
        if "=" in kv:
            key, value = kv.split("=", 1)
            env[key] = value

    console.print(f"\n[bold]Ejecutando app '{app_name}'...[/]")
    console.print("  [dim]Construyendo imágenes...[/]")

    build_result = subprocess.run(
        ["docker", "compose", "-f", str(compose_file), "build"],
        cwd=str(build_dir),
        env=env,
    )
    if build_result.returncode != 0:
        console.print("[red]✖[/] Error al construir las imágenes.")
        return

    console.print("  [dim]Iniciando contenedores...[/]")

    try:
        subprocess.run(
            ["docker", "compose", "-f", str(compose_file), "up", "--abort-on-container-exit"],
            cwd=str(build_dir),
            env=env,
        )
    except KeyboardInterrupt:
        console.print("\n  [dim]Deteniendo contenedores...[/]")
    finally:
        subprocess.run(
            ["docker", "compose", "-f", str(compose_file), "down"],
            cwd=str(build_dir),
            env=env,
            capture_output=True,
        )
        console.print("  [green]✔[/] Contenedores detenidos")


def _run_local(build_dir: Path, name: str, port: int, env: dict):
    console.print(f"\n[bold]Ejecutando MCP server '{name}' en modo local...[/]")
    console.print(f"  Puerto: {port}")
    console.print(f"  Directorio: {build_dir}")

    requirements_txt = build_dir / "requirements.txt"
    if requirements_txt.exists():
        console.print("  [dim]Instalando dependencias...[/]")
        result = subprocess.run(
            ["pip", "install", "-q", "-r", str(requirements_txt)],
            capture_output=True,
        )
        if result.returncode != 0:
            console.print("  [dim]Intentando con uv pip install...[/]")
            subprocess.run(
                ["uv", "pip", "install", "-q", "-r", str(requirements_txt)],
                check=False,
            )

    env["MCP_PORT"] = str(port)
    env["PORT"] = str(port)

    console.print(Panel.fit(
        f"[bold]MCP Inspector[/]: http://localhost:5173\n"
        f"[bold]Servidor[/]: http://localhost:{port}",
        title="Endpoints",
    ))

    server_py = build_dir / "server.py"
    subprocess.run(
        ["python", str(server_py)],
        env=env,
        cwd=str(build_dir),
    )


def _run_docker(build_dir: Path, name: str, port: int, env: dict):
    image_name = f"daedalus-mcp-{name}"

    console.print(f"\n[bold]Ejecutando MCP server '{name}' con Docker...[/]")
    console.print(f"  Puerto: {port}")
    console.print(f"  Imagen: {image_name}")

    console.print("  [dim]Construyendo imagen...[/]")
    build_result = subprocess.run(
        ["docker", "build", "-t", image_name, "."],
        cwd=str(build_dir),
    )
    if build_result.returncode != 0:
        console.print("[red]✖[/] Error al construir la imagen Docker.")
        return

    console.print("  [dim]Iniciando contenedor...[/]")

    cmd = [
        "docker", "run", "--rm",
        "-p", f"{port}:{port}",
    ]
    for key, value in env.items():
        cmd.extend(["-e", f"{key}={shlex.quote(value)}" if value else f"{key}="])
    cmd.append(image_name)

    console.print(Panel.fit(
        f"[bold]Servidor[/]: http://localhost:{port}",
        title="Endpoints",
    ))

    subprocess.run(cmd)


__all__ = ["run"]
