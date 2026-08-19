import click
import questionary
from rich.console import Console
from rich.table import Table

from daedalus.cli.context import cli_context
from daedalus.compiler.openapi_parser import parse_openapi_file
from daedalus.schema.tools import EndpointSelection, MCPMode, ToolSet, ToolSource

console = Console()


@click.group()
def tools():
    """Gestiona herramientas y MCP servers."""


@tools.command("import")
@click.option(
    "--source", "-s", "source_path", required=True,
    type=click.Path(exists=True),
    help="Ruta al archivo OpenAPI/Swagger",
)
@click.option("--mode", "-m", default="mcp", type=click.Choice(["mcp", "local"]), help="Modo de empaquetado")
@click.option("--name", "-n", required=True, help="Nombre del paquete de herramientas")
@click.option("--docker-port", "-p", type=int, default=None, help="Puerto para el servidor MCP dockerizado")
@click.option("--api-url", "-u", default=None, help="URL base de la API destino")
@click.option("--yes", "-y", "auto_yes", is_flag=True, default=False,
              help="Seleccionar todos los endpoints (sin checklist interactiva)")
def tools_import(
    source_path: str,
    mode: str,
    name: str,
    docker_port: int | None,
    api_url: str | None,
    auto_yes: bool,
):
    """Importa herramientas desde un archivo OpenAPI con selector interactivo de endpoints."""
    project = cli_context.project

    if project.get_tool_set(name):
        console.print(f"[yellow]⚠[/] El tool set '{name}' ya existe.")
        return

    try:
        parsed_endpoints = parse_openapi_file(source_path)
    except Exception as e:
        console.print(f"[red]✖[/] Error al parsear {source_path}: {e}")
        return

    if not parsed_endpoints:
        console.print(f"[yellow]⚠[/] No se encontraron endpoints en {source_path}.")
        return

    if auto_yes:
        selected_endpoints = parsed_endpoints
    else:
        choices = [
            questionary.Choice(
                title=ep.display_label,
                value=ep,
                checked=ep.selected,
            )
            for ep in parsed_endpoints
        ]
        selected_endpoints = questionary.checkbox(
            f"Selecciona endpoints para '{name}' ({len(parsed_endpoints)} encontrados):",
            choices=choices,
        ).ask()

        if selected_endpoints is None:
            console.print("[dim]Importación cancelada.[/]")
            return

    if not selected_endpoints:
        console.print("[yellow]⚠[/] No se seleccionó ningún endpoint. Abortando.")
        return

    endpoint_selections = [
        EndpointSelection(
            method=ep.method,
            path=ep.path,
            operation_id=ep.operation_id,
            selected=True,
        )
        for ep in selected_endpoints
    ]

    tool_set = ToolSet(
        name=name,
        source=ToolSource.OPENAPI,
        source_path=source_path,
        mode=MCPMode.DOCKER if mode == "mcp" else MCPMode.LOCAL,
        docker_port=docker_port,
        target_api_url=api_url,
        endpoints=endpoint_selections,
    )
    project.tool_sets.append(tool_set)
    cli_context.save_project()

    console.print(f"\n[green]✔[/] Tool set '{name}' importado con {len(endpoint_selections)} endpoint(s).")
    console.print(f"[dim]  Modo: {mode.upper()}{' en puerto ' + str(docker_port) if docker_port else ''}[/]")
    console.print(f"[dim]  Source: {source_path}[/]")
    if api_url:
        console.print(f"[dim]  Target API URL: {api_url}[/]")


@tools.command("list")
def tools_list():
    """Lista los tool sets del proyecto."""
    project = cli_context.project

    if not project.tool_sets:
        console.print("[dim]No hay tool sets definidos en el proyecto.[/]")
        return

    table = Table(title="Tool Sets del Proyecto")
    table.add_column("Nombre", style="cyan")
    table.add_column("Source", style="green")
    table.add_column("Endpoints", justify="right")
    table.add_column("Puerto", justify="right")
    table.add_column("API URL")

    for ts in project.tool_sets:
        n_endpoints = len(ts.endpoints)
        source_label = ts.source.value
        if ts.source_agent:
            source_label = f"agent:{ts.source_agent}"
        table.add_row(
            ts.name,
            source_label,
            str(n_endpoints),
            str(ts.docker_port) if ts.docker_port else "-",
            ts.target_api_url or "-",
        )

    console.print(table)


@tools.command("show")
@click.argument("name")
def tools_show(name: str):
    """Muestra los detalles de un tool set."""
    project = cli_context.project
    ts = project.get_tool_set(name)
    if not ts:
        console.print(f"[red]✖[/] Tool set '{name}' no encontrado.")
        return

    console.print(f"\n[bold cyan]{ts.name}[/]")
    console.print(f"  Source: {ts.source.value}")
    console.print(f"  Source path: {ts.source_path or '-'}")
    console.print(f"  Mode: {ts.mode.value}")
    console.print(f"  Docker port: {ts.docker_port or '-'}")
    console.print(f"  Target API URL: {ts.target_api_url or '-'}")

    if ts.endpoints:
        console.print(f"\n  [bold]Endpoints ({len(ts.endpoints)}):[/]")
        for ep in ts.endpoints:
            method_colored = f"[green]{ep.method.upper()}[/]"
            console.print(f"    {method_colored} {ep.path}  [dim]({ep.operation_id})[/]")


@tools.command("mcp-config")
@click.argument("name")
@click.option("--port", "-p", "docker_port", type=int, default=None, help="Puerto del servidor MCP")
@click.option("--api-url", "-u", default=None, help="URL base de la API destino")
def tools_mcp_config(name: str, docker_port: int | None, api_url: str | None):
    """Configura un tool set MCP (puerto, API URL)."""
    project = cli_context.project
    ts = project.get_tool_set(name)

    if not ts:
        console.print(f"[red]✖[/] Tool set '{name}' no encontrado.")
        return

    changed = False
    if docker_port is not None:
        ts.docker_port = docker_port
        changed = True
        console.print(f"[green]✔[/] Puerto actualizado a {docker_port}.")
    if api_url is not None:
        ts.target_api_url = api_url
        changed = True
        console.print(f"[green]✔[/] API URL actualizada a {api_url}.")

    if not changed:
        console.print("[yellow]⚠[/] Especifica --port y/o --api-url para modificar la configuración.")
        console.print("[dim]Usa 'tools show' para ver la configuración actual.[/]")
        return

    cli_context.save_project()
    console.print(f"[green]✔[/] Configuración de '{name}' guardada.")


@tools.command("remove")
@click.argument("name")
@click.option("--yes", "-y", is_flag=True, default=False, help="Confirmar eliminación")
def tools_remove(name: str, yes: bool):
    """Elimina un tool set del proyecto."""
    project = cli_context.project
    ts = project.get_tool_set(name)

    if not ts:
        console.print(f"[red]✖[/] Tool set '{name}' no encontrado.")
        return

    if not yes:
        console.print(f"[yellow]⚠[/] Esto eliminará el tool set '{name}' del proyecto.")
        confirm = click.confirm("¿Continuar?")
        if not confirm:
            console.print("[dim]Cancelado.[/]")
            return

    project.tool_sets = [t for t in project.tool_sets if t.name != name]
    cli_context.save_project()
    console.print(f"[green]✔[/] Tool set '{name}' eliminado.")


__all__ = ["tools"]
