import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.planning import PlanningConfig, PlanningStrategy

console = Console()


@click.group()
def planning():
    """Configura estrategia de planificación para la app."""


@planning.command("config")
@click.option("--enabled/--disabled", default=True, help="Habilitar/deshabilitar planificación")
@click.option(
    "--strategy", "-s",
    type=click.Choice([s.value for s in PlanningStrategy]),
    default="react",
    help="Estrategia de planificación",
)
@click.option("--max-steps", type=int, default=10, help="Número máximo de pasos")
@click.option("--reflection/--no-reflection", default=False, help="Permitir reflexión sobre pasos previos")
def planning_config(enabled: bool, strategy: str, max_steps: int, reflection: bool):
    """Configura la planificación para la app."""
    daedalus_app = cli_context.app
    daedalus_app.planning = PlanningConfig(
        enabled=enabled,
        strategy=PlanningStrategy(strategy),
        max_steps=max_steps,
        enable_reflection=reflection,
    )
    cli_context.save_app()
    status = "habilitada" if enabled else "deshabilitada"
    reflection_str = "con reflexión" if reflection else "sin reflexión"
    console.print(f"[green]✔[/] Planificación {status} ({strategy}, max {max_steps} pasos, {reflection_str}).")


__all__ = ["planning"]
