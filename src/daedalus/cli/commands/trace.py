import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.trace import TraceBackend, TraceConfig

console = Console()


@click.group()
def trace():
    """Configura observabilidad y tracing."""


@trace.command("config")
@click.option(
    "--backend", "-b",
    type=click.Choice([t.value for t in TraceBackend]),
    default="console",
    help="Backend de telemetría",
)
@click.option("--project-id", default=None, help="ID del proyecto GCP")
@click.option("--api-key", default=None, help="API key para el backend")
@click.option("--log-level", default="INFO", help="Nivel de logging")
def trace_config(
    backend: str,
    project_id: str | None,
    api_key: str | None,
    log_level: str,
):
    """Configura la observabilidad del proyecto."""
    project = cli_context.project

    config = TraceConfig(
        backend=TraceBackend(backend),
        project_id=project_id,
        api_key=api_key,
        log_level=log_level,
    )
    project.trace = config
    cli_context.save_project()
    console.print(f"[green]✔[/] Tracing configurado: {backend} (log: {log_level}).")


__all__ = ["trace"]
