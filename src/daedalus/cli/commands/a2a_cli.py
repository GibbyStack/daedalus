import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.a2a import A2AConfig, A2AMode

console = Console()


@click.group()
def a2a():
    """Configura Agent-to-Agent Protocol para la app."""


@a2a.command("config")
@click.option("--enabled/--disabled", default=True, help="Habilitar/deshabilitar A2A")
@click.option(
    "--mode", "-m", required=True,
    type=click.Choice([m.value for m in A2AMode]),
    help="Modo: expose o consume",
)
@click.option("--agent", "-a", "agent_names", multiple=True, help="Agente a exponer (modo expose, repetible)")
@click.option("--all-agents", is_flag=True, help="Exponer todos los agentes (modo expose)")
@click.option("--service-name", default=None, help="Nombre del servicio A2A (modo expose)")
@click.option("--remote-url", default=None, help="URL del agente remoto (modo consume)")
@click.option("--remote-name", default=None, help="Nombre del agente remoto (modo consume)")
def a2a_config(
    enabled: bool,
    mode: str,
    agent_names: tuple[str],
    all_agents: bool,
    service_name: str | None,
    remote_url: str | None,
    remote_name: str | None,
):
    """Configura A2A Protocol para la app."""
    daedalus_app = cli_context.app

    agents = list(agent_names)
    if all_agents and mode == "expose":
        agents = [a.name for a in daedalus_app.agents]

    daedalus_app.a2a = A2AConfig(
        enabled=enabled,
        mode=A2AMode(mode),
        agents_to_expose=agents,
        service_name=service_name,
        remote_agent_url=remote_url,
        remote_agent_name=remote_name,
    )
    cli_context.save_app()
    if mode == "expose":
        agents_str = ", ".join(agents) if agents else "ninguno"
        mode_str = f"exponiendo {len(agents)} agente(s): {agents_str}"
    else:
        mode_str = f"consumiendo '{remote_name}'"
    console.print(f"[green]✔[/] A2A {mode}: {mode_str}.")


__all__ = ["a2a"]
