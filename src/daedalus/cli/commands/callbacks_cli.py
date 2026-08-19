import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.callbacks import Callback, CallbackPoint

console = Console()


@click.group()
def callbacks():
    """Gestiona callbacks del ciclo de vida de los agentes."""


@callbacks.command("add")
@click.argument("name")
@click.option(
    "--point", "-p", required=True,
    type=click.Choice([c.value for c in CallbackPoint]),
    help="Punto de inyección",
)
@click.option("--agent", "-a", "agent_name", default=None, help="Agente al que aplica (None = todos)")
@click.option("--description", "-d", default=None, help="Descripción de lo que hace el callback")
def callbacks_add(name: str, point: str, agent_name: str | None, description: str | None):
    """Agrega un callback (metadata, sin código)."""
    daedalus_app = cli_context.app

    for existing in daedalus_app.callbacks:
        if existing.name == name:
            console.print(f"[yellow]⚠[/] El callback '{name}' ya existe.")
            return

    cb = Callback(name=name, point=CallbackPoint(point), agent_name=agent_name, description=description)
    daedalus_app.callbacks.append(cb)
    cli_context.save_app()
    target = f"agente '{agent_name}'" if agent_name else "todos los agentes"
    console.print(f"[green]✔[/] Callback '{name}' agregado ({point}) para {target}.")


@callbacks.command("list")
def callbacks_list():
    """Lista los callbacks de la app."""
    daedalus_app = cli_context.app

    if not daedalus_app.callbacks:
        console.print("[dim]No hay callbacks definidos en esta app.[/]")
        return

    console.print(f"[bold]Callbacks[/] ({len(daedalus_app.callbacks)}):")
    for cb in daedalus_app.callbacks:
        target = f" → [dim]{cb.agent_name}[/]" if cb.agent_name else ""
        desc_str = f" — [dim]{cb.description}[/]" if cb.description else ""
        console.print(f"  • {cb.name} ({cb.point.value}){target}{desc_str}")


@callbacks.command("remove")
@click.argument("name")
@click.option("--yes", "-y", is_flag=True, help="Confirmar eliminación sin preguntar")
def callbacks_remove(name: str, yes: bool):
    """Elimina un callback de la app."""
    daedalus_app = cli_context.app

    if daedalus_app.get_callback(name) is None:
        console.print(f"[yellow]⚠[/] Callback '{name}' no encontrado.")
        return

    if not yes:
        if not click.confirm(f"¿Eliminar el callback '{name}'?"):
            console.print("[dim]Cancelado.[/]")
            return

    daedalus_app.remove_callback(name)
    cli_context.save_app()
    console.print(f"[green]✔[/] Callback '{name}' eliminado.")


@callbacks.command("edit")
@click.argument("name")
@click.option(
    "--point", "-p", default=None,
    type=click.Choice([c.value for c in CallbackPoint]),
    help="Nuevo punto de inyección",
)
@click.option("--agent", "-a", "agent_name", default=None, help="Nuevo agente al que aplica")
@click.option("--description", "-d", default=None, help="Nueva descripción")
def callbacks_edit(name: str, point: str | None, agent_name: str | None, description: str | None):
    """Modifica un callback existente."""
    daedalus_app = cli_context.app
    cb = daedalus_app.get_callback(name)

    if cb is None:
        console.print(f"[red]✖[/] Callback '{name}' no encontrado.")
        return

    changed = False
    if point is not None:
        cb.point = CallbackPoint(point)
        changed = True
    if agent_name is not None:
        cb.agent_name = agent_name
        changed = True
    if description is not None:
        cb.description = description
        changed = True

    if changed:
        cli_context.save_app()
        console.print(f"[green]✔[/] Callback '{name}' actualizado.")
    else:
        console.print("[dim]No se realizaron cambios (especifica al menos una opción).[/]")


__all__ = ["callbacks"]
