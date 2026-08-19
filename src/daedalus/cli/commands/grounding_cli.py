import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.grounding import GroundingConfig

console = Console()


@click.group()
def grounding():
    """Configura grounding (Google Search) para la app."""


@grounding.command("config")
@click.option("--enabled/--disabled", default=True, help="Habilitar/deshabilitar grounding")
@click.option("--google-search/--no-google-search", default=True, help="Usar Google Search como fuente")
@click.option("--threshold", type=float, default=0.7, help="Umbral de confianza (0.0-1.0)")
def grounding_config(enabled: bool, google_search: bool, threshold: float):
    """Configura grounding para la app."""
    daedalus_app = cli_context.app
    daedalus_app.grounding = GroundingConfig(
        enabled=enabled,
        google_search_enabled=google_search,
        dynamic_threshold=threshold,
    )
    cli_context.save_app()
    status = "habilitado" if enabled else "deshabilitado"
    sources = ["google_search"] if google_search else []
    src_str = f" (fuentes: {', '.join(sources)})" if sources else ""
    console.print(f"[green]✔[/] Grounding {status}{src_str} (threshold={threshold}).")


__all__ = ["grounding"]
