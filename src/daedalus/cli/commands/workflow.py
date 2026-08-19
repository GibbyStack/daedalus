import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.workflow import ConditionOperator, Edge, EdgeCondition, EdgeType, Interrupt, InterruptType

console = Console()


@click.group()
def workflow():
    """Diseña el grafo y flujo de trabajo."""


@workflow.command("set-entry")
@click.argument("agent")
def workflow_set_entry(agent: str):
    """Define el agente de entrada del grafo."""
    daedalus_app = cli_context.app

    if daedalus_app.get_agent(agent) is None:
        console.print(f"[yellow]⚠[/] El agente '{agent}' no existe. Se establecerá de todas formas.")

    daedalus_app.workflow.entry_point = agent
    cli_context.save_app()
    console.print(f"[green]✔[/] Nodo de entrada configurado: '{agent}'.")


@workflow.command("route")
@click.argument("origin")
@click.option("--to", "-t", "destination", required=True, help="Agente de destino")
@click.option("--condition-field", "-f", default=None, help="Campo del estado a evaluar (para ruta condicional)")
@click.option(
    "--condition-operator", "-o", default=None,
    type=click.Choice([c.value for c in ConditionOperator]),
    help="Operador de comparación",
)
@click.option("--condition-value", "-v", default=None, help="Valor a comparar")
@click.option("--type", "-y", "edge_type_override", default=None,
    type=click.Choice(["direct", "conditional", "parallel"]),
    help="Tipo de edge (por defecto: auto-detecta según condiciones)")
@click.option("--description", "-d", default=None, help="Descripción de la regla de enrutamiento")
def workflow_route(
    origin: str,
    destination: str,
    condition_field: str | None,
    condition_operator: str | None,
    condition_value: str | None,
    edge_type_override: str | None,
    description: str | None,
):
    """Crea una ruta (edge) entre dos agentes."""
    daedalus_app = cli_context.app

    if edge_type_override:
        edge_type = EdgeType(edge_type_override)
        condition = None
    elif condition_field and condition_operator:
        condition = EdgeCondition(
            field=condition_field,
            operator=ConditionOperator(condition_operator),
            value=condition_value,
        )
        edge_type = EdgeType.CONDITIONAL
    else:
        condition = None
        edge_type = EdgeType.DIRECT

    edge = Edge(
        from_agent=origin,
        to_agent=destination,
        type=edge_type,
        condition=condition,
        description=description,
    )
    daedalus_app.workflow.add_edge(edge)
    cli_context.save_app()
    type_label_map = {EdgeType.CONDITIONAL: "Condicional", EdgeType.PARALLEL: "Paralela", EdgeType.DIRECT: "Directa"}
    type_label = type_label_map.get(edge_type, str(edge_type.value))
    cond_info = f" (cuando {condition_field} {condition_operator} {condition_value})" if condition else ""
    console.print(f"[green]✔[/] Ruta {type_label} creada: {origin} -> {destination}{cond_info}.")


@workflow.command("add-interrupt")
@click.argument("agent")
@click.option(
    "--when", "-w", "interrupt_when", required=True,
    type=click.Choice(["before", "after"]),
    help="Momento de la interrupción",
)
@click.option("--description", "-d", default=None, help="Descripción de la interrupción")
def workflow_add_interrupt(agent: str, interrupt_when: str, description: str | None):
    """Configura un punto de interrupción Human-in-the-Loop."""
    daedalus_app = cli_context.app

    interrupt_type = InterruptType.BEFORE_NODE if interrupt_when == "before" else InterruptType.AFTER_NODE
    interrupt = Interrupt(
        agent_name=agent,
        interrupt_type=interrupt_type,
        description=description,
    )
    daedalus_app.workflow.interrupts.append(interrupt)
    cli_context.save_app()
    when_label = "Antes de ejecutar" if interrupt_when == "before" else "Después de ejecutar"
    console.print(f"[green]✔[/] Punto de interrupción (HITL) configurado para '{agent}'. {when_label}.")


@workflow.command("remove-route")
@click.argument("origin")
@click.option("--to", "-t", "destination", required=True, help="Agente de destino de la ruta a eliminar")
def workflow_remove_route(origin: str, destination: str):
    """Elimina una ruta (edge) entre dos agentes."""
    daedalus_app = cli_context.app

    if daedalus_app.workflow.remove_edge(origin, destination):
        cli_context.save_app()
        console.print(f"[green]✔[/] Ruta eliminada: {origin} -> {destination}.")
    else:
        console.print(f"[yellow]⚠[/] No se encontró la ruta: {origin} -> {destination}.")


@workflow.command("remove-interrupt")
@click.argument("agent")
@click.option(
    "--when", "-w", "interrupt_when", required=True,
    type=click.Choice(["before", "after"]),
    help="Momento de la interrupción a eliminar",
)
def workflow_remove_interrupt(agent: str, interrupt_when: str):
    """Elimina un punto de interrupción Human-in-the-Loop."""
    daedalus_app = cli_context.app

    interrupt_type = InterruptType.BEFORE_NODE if interrupt_when == "before" else InterruptType.AFTER_NODE
    if daedalus_app.workflow.remove_interrupt(agent, interrupt_type):
        cli_context.save_app()
        console.print(f"[green]✔[/] Punto de interrupción eliminado para '{agent}' ({interrupt_when}).")
    else:
        console.print(f"[yellow]⚠[/] No se encontró interrupción para '{agent}' ({interrupt_when}).")


@workflow.command("max-iterations")
@click.argument("iterations", type=click.IntRange(min=1))
def workflow_max_iterations(iterations: int):
    """Configura el máximo de iteraciones del loop del grafo."""
    daedalus_app = cli_context.app

    daedalus_app.workflow.max_iterations = iterations
    cli_context.save_app()
    console.print(f"[green]✔[/] Máximo de iteraciones del loop: {iterations}.")


__all__ = ["workflow"]
