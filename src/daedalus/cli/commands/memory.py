import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.memory import Memory, MemoryType, VectorDBProvider

console = Console()


@click.group()
def memory():
    """Configura estrategias de memoria."""


@memory.command("create")
@click.argument("name")
@click.option(
    "--type", "-t", "mem_type", required=True,
    type=click.Choice([t.value for t in MemoryType]),
    help="Tipo de memoria",
)
@click.option("--max-messages", "-m", type=int, default=None, help="Límite de mensajes (corto plazo)")
@click.option(
    "--vector-db", "-v",
    type=click.Choice([v.value for v in VectorDBProvider]),
    default=None,
    help="Proveedor Vector DB (largo plazo)",
)
@click.option("--connection-url", "-c", default=None, help="URL de conexión (puede ser variable de entorno)")
@click.option("--table", "-tb", default=None, help="Nombre de la tabla o índice")
@click.option("--description", "-d", default=None, help="Descripción de la memoria")
def memory_create(
    name: str,
    mem_type: str,
    max_messages: int | None,
    vector_db: str | None,
    connection_url: str | None,
    table: str | None,
    description: str | None,
):
    """Crea una configuración de memoria."""
    project = cli_context.project

    if project.get_memory(name):
        console.print(f"[yellow]⚠[/] La memoria '{name}' ya existe.")
        return

    memory_obj = Memory(
        name=name,
        type=MemoryType(mem_type),
        description=description,
        max_messages=max_messages,
        vector_db=VectorDBProvider(vector_db) if vector_db else None,
        connection_url=connection_url,
        table_name=table,
    )
    project.memories.append(memory_obj)
    cli_context.save_project()
    console.print(f"[green]✔[/] Memoria '{name}' ({mem_type}) creada.")


@memory.command("list")
def memory_list():
    """Lista las memorias configuradas en el proyecto."""
    project = cli_context.project

    if not project.memories:
        console.print("[dim]No hay memorias definidas en este proyecto.[/]")
        return

    console.print(f"[bold]Memorias[/] ({len(project.memories)}):")
    for mem in project.memories:
        db_info = f" [{mem.vector_db.value}]" if mem.vector_db else ""
        desc_str = f" — [dim]{mem.description}[/]" if mem.description else ""
        console.print(f"  • {mem.name} ({mem.type.value}){db_info}{desc_str}")


@memory.command("remove")
@click.argument("name")
@click.option("--yes", "-y", is_flag=True, help="Confirmar eliminación sin preguntar")
def memory_remove(name: str, yes: bool):
    """Elimina una configuración de memoria del proyecto."""
    project = cli_context.project

    if project.get_memory(name) is None:
        console.print(f"[yellow]⚠[/] Memoria '{name}' no encontrada.")
        return

    if not yes:
        if not click.confirm(f"¿Eliminar la memoria '{name}'?"):
            console.print("[dim]Cancelado.[/]")
            return

    project.remove_memory_def(name)
    cli_context.save_project()
    console.print(f"[green]✔[/] Memoria '{name}' eliminada.")


@memory.command("edit")
@click.argument("name")
@click.option("--max-messages", "-m", type=int, default=None, help="Nuevo límite de mensajes")
@click.option("--description", "-d", default=None, help="Nueva descripción")
@click.option("--connection-url", "-c", default=None, help="Nueva URL de conexión")
@click.option("--table", "-tb", default=None, help="Nuevo nombre de tabla")
def memory_edit(
    name: str,
    max_messages: int | None,
    description: str | None,
    connection_url: str | None,
    table: str | None,
):
    """Modifica una configuración de memoria existente."""
    project = cli_context.project
    memory = project.get_memory(name)

    if memory is None:
        console.print(f"[red]✖[/] Memoria '{name}' no encontrada.")
        return

    changed = False
    if max_messages is not None:
        memory.max_messages = max_messages
        changed = True
    if description is not None:
        memory.description = description
        changed = True
    if connection_url is not None:
        memory.connection_url = connection_url
        changed = True
    if table is not None:
        memory.table_name = table
        changed = True

    if changed:
        cli_context.save_project()
        console.print(f"[green]✔[/] Memoria '{name}' actualizada.")
    else:
        console.print("[dim]No se realizaron cambios (especifica al menos una opción).[/]")


__all__ = ["memory"]
