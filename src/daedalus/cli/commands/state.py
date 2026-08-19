import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.state import GraphState, StateField, StateFieldType, StateReducer

console = Console()


@click.group()
def state():
    """Gestiona el estado del workflow (graph state)."""


@state.command("init")
def state_init():
    """Inicializa el esquema de estado base."""
    daedalus_app = cli_context.app
    daedalus_app.state = GraphState(messages_enabled=True, fields=[])
    cli_context.save_app()
    console.print("[green]✔[/] Esquema de estado inicializado. Incluye 'messages' (List[BaseMessage]).")


@state.command("add")
@click.argument("name")
@click.option(
    "--type", "-t", "field_type", required=True,
    type=click.Choice([t.value for t in StateFieldType]),
    help="Tipo de dato",
)
@click.option(
    "--reducer", "-r", default="overwrite",
    type=click.Choice([r.value for r in StateReducer]),
    help="Comportamiento del campo",
)
@click.option("--default", "-d", "default_value", default=None, help="Valor por defecto")
def state_add(name: str, field_type: str, reducer: str, default_value: str | None):
    """Agrega un campo al estado del workflow."""
    daedalus_app = cli_context.app

    field = StateField(
        name=name,
        type=StateFieldType(field_type),
        reducer=StateReducer(reducer),
        default=default_value,
    )

    try:
        daedalus_app.state.add_field(field)
        cli_context.save_app()
        reducer_label = "Sobrescribir" if reducer == "overwrite" else "Añadir" if reducer == "append" else "Merge"
        console.print(f"[green]✔[/] Campo '{name}' ({field_type}) agregado. Reducer: {reducer_label}.")
    except ValueError as e:
        console.print(f"[red]✖[/] {e}")


@state.command("show")
def state_show():
    """Muestra el esquema de estado actual."""
    daedalus_app = cli_context.app
    graph_state = daedalus_app.state

    console.print("[bold]Estructura del Grafo (State Schema):[/]")
    console.print("{")

    if graph_state.messages_enabled:
        console.print('  "messages": "List[BaseMessage] (Reducer: Add)",')

    for field in graph_state.fields:
        reducer_str = {
            StateReducer.OVERWRITE: "Overwrite",
            StateReducer.APPEND: "Add",
            StateReducer.MERGE: "Merge",
        }[field.reducer]
        default_str = f" (default: {field.default})" if field.default is not None else ""
        console.print(f'  "{field.name}": "{field.type.value} (Reducer: {reducer_str})"{default_str},')

    console.print("}")


@state.command("remove")
@click.argument("name")
def state_remove(name: str):
    """Elimina un campo del estado del workflow."""
    daedalus_app = cli_context.app

    if daedalus_app.state.remove_field(name):
        cli_context.save_app()
        console.print(f"[green]✔[/] Campo '{name}' eliminado del estado.")
    else:
        console.print(f"[yellow]⚠[/] Campo '{name}' no encontrado en el estado.")


@state.command("edit")
@click.argument("name")
@click.option(
    "--type", "-t", "field_type", default=None,
    type=click.Choice([t.value for t in StateFieldType]),
    help="Nuevo tipo de dato",
)
@click.option(
    "--reducer", "-r", default=None,
    type=click.Choice([r.value for r in StateReducer]),
    help="Nuevo comportamiento",
)
@click.option("--default", "-d", "default_value", default=None, help="Nuevo valor por defecto")
def state_edit(name: str, field_type: str | None, reducer: str | None, default_value: str | None):
    """Modifica un campo existente del estado."""
    daedalus_app = cli_context.app

    updated = daedalus_app.state.update_field(
        name=name,
        field_type=StateFieldType(field_type) if field_type else None,
        reducer=StateReducer(reducer) if reducer else None,
        default=default_value,
    )
    if updated:
        cli_context.save_app()
        console.print(f"[green]✔[/] Campo '{name}' actualizado.")
    else:
        console.print(f"[yellow]⚠[/] Campo '{name}' no encontrado en el estado.")


__all__ = ["state"]
