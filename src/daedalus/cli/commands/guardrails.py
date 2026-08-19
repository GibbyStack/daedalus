import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.guardrails import GuardrailsConfig, SafetyCategory, SafetySetting, SafetyThreshold

console = Console()


@click.group()
def guardrails():
    """Configura filtros de seguridad y guardrails."""


@guardrails.command("config")
@click.option("--enabled/--disabled", default=True, help="Habilitar guardrails")
@click.option("--block-prompt-injection/--no-block-prompt-injection", default=True, help="Bloquear inyección de prompt")
@click.option("--max-input-length", type=int, default=None, help="Longitud máxima del input")
def guardrails_config(enabled: bool, block_prompt_injection: bool, max_input_length: int | None):
    """Configura los guardrails globales del proyecto."""
    project = cli_context.project

    config = GuardrailsConfig(
        enabled=enabled,
        block_prompt_injection=block_prompt_injection,
        max_input_length=max_input_length,
        safety_settings=[
            SafetySetting(category=SafetyCategory.HARASSMENT, threshold=SafetyThreshold.BLOCK_MEDIUM),
            SafetySetting(category=SafetyCategory.HATE_SPEECH, threshold=SafetyThreshold.BLOCK_MEDIUM),
            SafetySetting(category=SafetyCategory.SEXUALLY_EXPLICIT, threshold=SafetyThreshold.BLOCK_HIGH),
            SafetySetting(category=SafetyCategory.DANGEROUS_CONTENT, threshold=SafetyThreshold.BLOCK_HIGH),
        ],
    )
    project.guardrails = config
    cli_context.save_project()
    status = "habilitados" if enabled else "deshabilitados"
    console.print(f"[green]✔[/] Guardrails {status}.")


__all__ = ["guardrails"]
