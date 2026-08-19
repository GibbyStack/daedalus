import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.session import SessionConfig, SessionPersistence

console = Console()


def _resolve_database_url(
    persistence: SessionPersistence, database_url: str | None
) -> str | None:
    if database_url:
        return database_url
    if persistence in (SessionPersistence.POSTGRESQL, SessionPersistence.CLOUD_SQL):
        return "$DATABASE_URL"
    return None


@click.group()
def session():
    """Configura la persistencia de sesiones de una app."""


@session.command("config")
@click.option(
    "--persistence", "-p", required=True,
    type=click.Choice([p.value for p in SessionPersistence]),
    help="Tipo de persistencia",
)
@click.option("--database-url", "-d", default=None, help="URL de conexión a la BD")
@click.option("--table", "-t", default="agent_sessions", help="Nombre de la tabla")
@click.option("--dialect", default="postgresql", help="Dialecto de BD")
@click.option("--redis-url", default=None, help="URL de conexión a Redis")
@click.option("--firestore-project", default=None, help="Project ID de GCP para Firestore")
def session_config(
    persistence: str,
    database_url: str | None,
    table: str,
    dialect: str,
    redis_url: str | None,
    firestore_project: str | None,
):
    """Configura la persistencia de sesiones de la app."""
    daedalus_app = cli_context.app
    persistence_enum = SessionPersistence(persistence)
    resolved_url = _resolve_database_url(persistence_enum, database_url)

    config = SessionConfig(
        persistence=persistence_enum,
        database_url=resolved_url,
        table_name=table,
        database_dialect=dialect,
        redis_url=redis_url,
        firestore_project=firestore_project,
    )
    daedalus_app.session = config
    cli_context.save_app()
    if resolved_url == "$DATABASE_URL":
        console.print(
            f"[green]✔[/] Sesiones configuradas para '{cli_context.app_name}': {persistence} "
            "(database_url por defecto: $DATABASE_URL)."
        )
    else:
        console.print(f"[green]✔[/] Sesiones configuradas para '{cli_context.app_name}': {persistence}.")


__all__ = ["session"]
