import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.evaluation import EvaluationConfig

console = Console()


@click.group()
def evaluation():
    """Configura evaluación automatizada para la app."""


@evaluation.command("config")
@click.option("--enabled/--disabled", default=True, help="Habilitar/deshabilitar evaluación")
@click.option("--dataset", "-d", default=None, help="Ruta al dataset de evaluación (.evalset.json)")
@click.option("--conformance/--no-conformance", default=False, help="Habilitar conformance testing")
@click.option("--conformance-path", default="./tests", help="Ruta a tests de conformance")
def evaluation_config(enabled: bool, dataset: str | None, conformance: bool, conformance_path: str):
    """Configura la evaluación automatizada para la app."""
    daedalus_app = cli_context.app
    daedalus_app.evaluation = EvaluationConfig(
        enabled=enabled,
        eval_dataset_path=dataset,
        conformance_enabled=conformance,
        conformance_tests_path=conformance_path,
    )
    cli_context.save_app()
    status = "habilitada" if enabled else "deshabilitada"
    extras = []
    if dataset:
        extras.append(f"dataset={dataset}")
    if conformance:
        extras.append("conformance")
    extras_str = f" ({'; '.join(extras)})" if extras else ""
    console.print(f"[green]✔[/] Evaluación {status}{extras_str}.")


__all__ = ["evaluation"]
