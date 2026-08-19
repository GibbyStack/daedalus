from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from daedalus.cli.context import WORKSPACE_PATH, cli_context

console = Console()


@click.group()
def workspace():
    """Gestiona el workspace del usuario (~/.daedalus/workspace.json)."""


@workspace.command("list")
def workspace_list():
    """Lista los proyectos registrados en el workspace."""
    ws = cli_context.workspace

    if not ws.projects:
        console.print("[dim]No hay proyectos registrados.[/]")
        console.print(f"Workspace: [dim]{WORKSPACE_PATH}[/]")
        return

    table = Table(title=f"Workspace ({len(ws.projects)} proyectos)")
    table.add_column("Nombre", style="bold")
    table.add_column("Ruta")
    table.add_column("Existe")

    for project in ws.projects:
        exists = "✓" if Path(project.path).exists() else "✗"
        table.add_row(project.name, project.path, exists)

    console.print(table)


@workspace.command("add")
@click.argument("path", type=click.Path(exists=True, file_okay=False))
@click.option("--name", "-n", default=None, help="Nombre del proyecto (por defecto: nombre del directorio)")
def workspace_add(path: str, name: str | None):
    """Registra un proyecto existente en el workspace."""
    project_path = Path(path).resolve()
    project_file = project_path / ".daedalus" / "project.json"

    if not project_file.exists():
        console.print(f"[red]✖[/] No se encontró .daedalus/project.json en '{project_path}'.")
        console.print("   Asegúrate de que el proyecto fue inicializado con 'daedalus init'.")
        return

    if name is None:
        name = project_path.name

    ws = cli_context.workspace
    try:
        ws.add_project(name, str(project_path))
    except ValueError:
        console.print(f"[yellow]⚠[/] El proyecto '{name}' ya está registrado.")
        return

    cli_context.save_workspace()
    console.print(f"[green]✔[/] Proyecto '{name}' registrado en el workspace.")


@workspace.command("remove")
@click.argument("name")
def workspace_remove(name: str):
    """Elimina un proyecto del workspace (no borra los archivos)."""
    ws = cli_context.workspace

    if not ws.remove_project(name):
        console.print(f"[yellow]⚠[/] Proyecto '{name}' no encontrado en el workspace.")
        return

    cli_context.save_workspace()
    console.print(f"[green]✔[/] Proyecto '{name}' eliminado del workspace (archivos intactos).")


__all__ = ["workspace"]
