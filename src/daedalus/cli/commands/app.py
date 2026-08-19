import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.serialization import init_app

console = Console()


@click.group()
def app():
    """Gestiona las apps dentro de un proyecto."""


@app.command("create")
@click.argument("name")
@click.option("--description", "-d", default=None, help="Descripción de la app")
def app_create(name: str, description: str | None):
    """Crea una nueva app en el proyecto actual."""
    project = cli_context.project
    project_dir = cli_context.project_dir

    daedalus_app, updated_project = init_app(project, project_dir, name)
    if description:
        daedalus_app.description = description
        cli_context._app = daedalus_app
        cli_context.set_app(name)
        cli_context.save_app()

    console.print(f"[green]✔[/] App '{name}' creada en [dim].daedalus/apps/{name}.json[/]")
    console.print("[green]✔[/] Registrada en [dim].daedalus/project.json[/]")


@app.command("list")
def app_list():
    """Lista las apps del proyecto actual."""
    project = cli_context.project

    if not project.apps:
        console.print("[dim]No hay apps en este proyecto.[/]")
        console.print("   Crea una con: [bold]daedalus app create <nombre>[/]")
        return

    console.print(f"[bold]Apps en '{project.name}'[/] ({len(project.apps)}):")
    for app_name in project.apps:
        app_path = cli_context.project_dir / ".daedalus" / "apps" / f"{app_name}.json"
        size = ""
        if app_path.exists():
            size = f" ({app_path.stat().st_size} bytes)"
        console.print(f"  • {app_name}{size}")


@app.command("remove")
@click.argument("name")
@click.confirmation_option(prompt="¿Estás seguro de eliminar esta app?")
def app_remove(name: str):
    """Elimina una app del proyecto (borra el archivo)."""
    import os

    project = cli_context.project
    project_dir = cli_context.project_dir

    if name not in project.apps:
        console.print(f"[yellow]⚠[/] App '{name}' no encontrada.")
        return

    app_path = project_dir / ".daedalus" / "apps" / f"{name}.json"
    if project.remove_app(name):
        cli_context.save_project()
        if app_path.exists():
            os.remove(app_path)
        console.print(f"[green]✔[/] App '{name}' eliminada.")


@app.command("set-global-instruction")
@click.option("--app", "-a", "app_name", required=True, help="Nombre de la app")
@click.option("--text", "-t", required=True, help="Instrucción global para todos los agentes de la app")
def app_set_global_instruction(app_name: str, text: str):
    """Define la instrucción global de la app (inyectada en todos los agentes)."""
    cli_context.set_app(app_name)
    daedalus_app = cli_context.app
    daedalus_app.global_instruction = text
    cli_context.save_app()
    console.print(f"[green]✔[/] Global instruction definida para '{app_name}'.")


__all__ = ["app"]
