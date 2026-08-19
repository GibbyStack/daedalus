import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.code_exec import CodeExecConfig, CodeExecLanguage

console = Console()


@click.group()
def code_exec():
    """Configura ejecución de código para la app."""


@code_exec.command("config")
@click.option("--enabled/--disabled", default=True, help="Habilitar/deshabilitar code execution")
@click.option(
    "--language", "-l",
    type=click.Choice([c.value for c in CodeExecLanguage]),
    default="python",
    help="Lenguaje permitido",
)
@click.option("--sandbox/--no-sandbox", default=True, help="Ejecutar en sandbox aislado")
@click.option("--timeout", type=int, default=30, help="Timeout en segundos")
def code_exec_config(enabled: bool, language: str, sandbox: bool, timeout: int):
    """Configura la ejecución de código para la app."""
    daedalus_app = cli_context.app
    daedalus_app.code_exec = CodeExecConfig(
        enabled=enabled,
        language=CodeExecLanguage(language),
        use_sandbox=sandbox,
        timeout_seconds=timeout,
    )
    cli_context.save_app()
    status = "habilitado" if enabled else "deshabilitado"
    sandbox_str = "con sandbox" if sandbox else "sin sandbox"
    console.print(f"[green]✔[/] Code execution {status} ({language}, {sandbox_str}, timeout {timeout}s).")


__all__ = ["code_exec"]
