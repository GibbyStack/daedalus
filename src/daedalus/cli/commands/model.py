import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.model import ModelPreset, ModelProvider

console = Console()


@click.group()
def model():
    """Gestiona presets de modelos LLM."""


@model.command("preset")
@click.argument("name")
@click.option(
    "--provider", "-p", required=True,
    type=click.Choice([p.value for p in ModelProvider]),
    help="Proveedor del modelo",
)
@click.option("--model-name", "-m", "model_id", required=True, help="Identificador del modelo (ej. gemini-1.5-pro)")
@click.option("--temperature", "-t", type=float, default=0.2, help="Temperatura (0.0-2.0)")
@click.option("--max-tokens", type=int, default=1024, help="Máximo de tokens en la respuesta")
def model_preset(
    name: str,
    provider: str,
    model_id: str,
    temperature: float,
    max_tokens: int,
):
    """Crea un preset de modelo LLM."""
    project = cli_context.project

    if project.get_model_preset(name):
        console.print(f"[yellow]⚠[/] El preset '{name}' ya existe.")
        return

    preset = ModelPreset(
        name=name,
        provider=ModelProvider(provider),
        model=model_id,
        temperature=temperature,
        max_output_tokens=max_tokens,
    )
    project.model_presets.append(preset)
    cli_context.save_project()
    console.print(f"[green]✔[/] Model preset '{name}' creado ({provider}/{model_id}, temp={temperature}).")


@model.command("list")
def model_list():
    """Lista los presets de modelos del proyecto."""
    project = cli_context.project

    if not project.model_presets:
        console.print("[dim]No hay model presets definidos en este proyecto.[/]")
        return

    console.print(f"[bold]Model Presets[/] ({len(project.model_presets)}):")
    for mp in project.model_presets:
        console.print(
            f"  • {mp.name} → {mp.provider.value}/{mp.model} "
            f"(temp={mp.temperature}, max_tokens={mp.max_output_tokens})"
        )


@model.command("remove")
@click.argument("name")
@click.option("--yes", "-y", is_flag=True, help="Confirmar eliminación sin preguntar")
def model_remove(name: str, yes: bool):
    """Elimina un preset de modelo del proyecto."""
    project = cli_context.project

    if project.get_model_preset(name) is None:
        console.print(f"[yellow]⚠[/] Preset '{name}' no encontrado.")
        return

    if not yes:
        if not click.confirm(f"¿Eliminar el preset '{name}'?"):
            console.print("[dim]Cancelado.[/]")
            return

    project.remove_model_preset(name)
    cli_context.save_project()
    console.print(f"[green]✔[/] Model preset '{name}' eliminado.")


@model.command("edit")
@click.argument("name")
@click.option(
    "--provider", "-p", default=None,
    type=click.Choice([p.value for p in ModelProvider]),
    help="Nuevo proveedor",
)
@click.option("--model-name", "-m", "model_id", default=None, help="Nuevo identificador del modelo")
@click.option("--temperature", "-t", type=float, default=None, help="Nueva temperatura (0.0-2.0)")
@click.option("--max-tokens", type=int, default=None, help="Nuevo máximo de tokens")
def model_edit(
    name: str,
    provider: str | None,
    model_id: str | None,
    temperature: float | None,
    max_tokens: int | None,
):
    """Modifica un preset de modelo existente."""
    project = cli_context.project
    preset = project.get_model_preset(name)

    if preset is None:
        console.print(f"[red]✖[/] Preset '{name}' no encontrado.")
        return

    changed = False
    if provider is not None:
        preset.provider = ModelProvider(provider)
        changed = True
    if model_id is not None:
        preset.model = model_id
        changed = True
    if temperature is not None:
        preset.temperature = temperature
        changed = True
    if max_tokens is not None:
        preset.max_output_tokens = max_tokens
        changed = True

    if changed:
        cli_context.save_project()
        console.print(f"[green]✔[/] Model preset '{name}' actualizado.")
    else:
        console.print("[dim]No se realizaron cambios (especifica al menos una opción).[/]")


__all__ = ["model"]
