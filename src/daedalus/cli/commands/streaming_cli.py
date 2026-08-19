import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.streaming import StreamingConfig, StreamingMode

console = Console()


@click.group()
def streaming():
    """Configura streaming (Gemini Live API) para la app."""


@streaming.command("config")
@click.option("--enabled/--disabled", default=True, help="Habilitar/deshabilitar streaming")
@click.option(
    "--mode", "-m",
    type=click.Choice([s.value for s in StreamingMode]),
    default="text",
    help="Modo de streaming",
)
@click.option("--voice", default="Puck", help="Nombre de la voz (modo audio)")
@click.option("--format", "-f", "audio_format", default="pcm16", help="Formato de audio")
@click.option("--interruptions/--no-interruptions", default=True, help="Permitir interrupciones del usuario")
def streaming_config(enabled: bool, mode: str, voice: str, audio_format: str, interruptions: bool):
    """Configura streaming para la app."""
    daedalus_app = cli_context.app
    daedalus_app.streaming = StreamingConfig(
        enabled=enabled,
        mode=StreamingMode(mode),
        voice_name=voice,
        audio_format=audio_format,
        enable_interruptions=interruptions,
    )
    cli_context.save_app()
    status = "habilitado" if enabled else "deshabilitado"
    console.print(f"[green]✔[/] Streaming {status} ({mode}, voz={voice}).")


__all__ = ["streaming"]
