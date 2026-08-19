import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.artifacts import ArtifactConfig, ArtifactStorage

console = Console()


@click.group()
def artifacts():
    """Configura manejo de artifacts (archivos/binarios) para la app."""


@artifacts.command("config")
@click.option("--enabled/--disabled", default=True, help="Habilitar/deshabilitar artifacts")
@click.option(
    "--storage", "-s",
    type=click.Choice([s.value for s in ArtifactStorage]),
    default="local",
    help="Backend de almacenamiento",
)
@click.option("--max-size", type=int, default=10, help="Tamaño máximo de archivo en MB")
@click.option("--path", "-p", "bucket_or_path", default=None, help="Bucket o ruta para artifacts")
@click.option("--versioning/--no-versioning", default=True, help="Habilitar versionado")
def artifacts_config(
    enabled: bool,
    storage: str,
    max_size: int,
    bucket_or_path: str | None,
    versioning: bool,
):
    """Configura el manejo de artifacts para la app."""
    daedalus_app = cli_context.app
    daedalus_app.artifacts = ArtifactConfig(
        enabled=enabled,
        storage=ArtifactStorage(storage),
        max_file_size_mb=max_size,
        bucket_or_path=bucket_or_path,
        versioning=versioning,
    )
    cli_context.save_app()
    status = "habilitados" if enabled else "deshabilitados"
    console.print(f"[green]✔[/] Artifacts {status} ({storage}, max {max_size}MB).")


__all__ = ["artifacts"]
