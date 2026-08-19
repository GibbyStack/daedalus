from pathlib import Path

import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.agent import Agent, AgentRole

console = Console()


def _resolve_prompt(prompt: str) -> tuple[str, bool]:
    """Devuelve (contenido, cargado_desde_archivo). Carga desde archivo .txt si corresponde."""
    looks_like_file = (
        len(prompt) < 255
        and prompt.endswith(".txt")
        and ("/" in prompt or "\\" in prompt or " " not in prompt)
    )
    if not looks_like_file:
        return prompt, False
    try:
        prompt_path = Path(prompt)
        if prompt_path.exists():
            return prompt_path.read_text(encoding="utf-8"), True
    except OSError:
        pass
    return prompt, False


@click.group()
def agents():
    """Crea y configura agentes."""


@agents.command("create")
@click.argument("name")
@click.option("--role", "-r", required=True, type=click.Choice(["worker", "coordinator"]), help="Rol del agente")
@click.option("--model", "-m", default="gemini-1.5-flash", help="Modelo fundacional")
@click.option("--prompt", "-p", required=True, help="System prompt (o ruta a archivo .txt)")
@click.option("--description", "-d", default=None, help="Descripción del propósito del agente")
@click.option("--preset", default=None, help="Nombre del model preset a usar")
def agents_create(name: str, role: str, model: str, prompt: str, description: str | None, preset: str | None):
    """Crea un nuevo agente."""
    daedalus_app = cli_context.app

    if daedalus_app.get_agent(name):
        console.print(f"[yellow]⚠[/] El agente '{name}' ya existe en esta app.")
        return

    system_prompt, source = _resolve_prompt(prompt)
    if source:
        console.print(f"[dim]System prompt cargado desde {prompt}[/]")

    agent = Agent(
        name=name,
        role=AgentRole(role),
        model=model,
        system_prompt=system_prompt,
        description=description,
        model_preset=preset,
    )
    daedalus_app.agents.append(agent)
    cli_context.save_app()
    console.print(f"[green]✔[/] Agente '{name}' ({role}) creado.")


@agents.command("attach")
@click.argument("name")
@click.option("--tools", "-t", multiple=True, help="Herramientas a vincular (puede repetirse)")
@click.option("--memories", "-m", multiple=True, help="Memorias a vincular (puede repetirse)")
@click.option("--sub-agents", "-s", multiple=True, help="Sub-agentes a vincular (puede repetirse)")
@click.option("--agent-tools", multiple=True, help="Agentes a exponer como tools (AgentTool, puede repetirse)")
@click.option("--skills", multiple=True, help="Skills a vincular (puede repetirse)")
def agents_attach(
    name: str,
    tools: tuple[str],
    memories: tuple[str],
    sub_agents: tuple[str],
    agent_tools: tuple[str],
    skills: tuple[str],
):
    """Vincula recursos (herramientas, memoria, sub-agentes, skills) a un agente."""
    daedalus_app = cli_context.app
    agent = daedalus_app.get_agent(name)

    if agent is None:
        console.print(f"[red]✖[/] Agente '{name}' no encontrado.")
        return

    changed = False

    for tool_name in tools:
        if tool_name not in agent.tools:
            agent.tools.append(tool_name)
            console.print(f"[green]✔[/] Tool '{tool_name}' vinculada.")
            changed = True

    for memory_name in memories:
        if memory_name not in agent.memories:
            agent.memories.append(memory_name)
            console.print(f"[green]✔[/] Memoria '{memory_name}' vinculada.")
            changed = True

    for sub_agent_name in sub_agents:
        if sub_agent_name not in agent.sub_agents:
            agent.sub_agents.append(sub_agent_name)
            console.print(f"[green]✔[/] Sub-agente '{sub_agent_name}' vinculado (transferencia de control).")
            changed = True

    for agent_tool_name in agent_tools:
        if agent_tool_name not in agent.agent_tools:
            agent.agent_tools.append(agent_tool_name)
            console.print(f"[green]✔[/] Agente '{agent_tool_name}' expuesto como AgentTool.")
            changed = True

    for skill_name in skills:
        if skill_name not in agent.skills:
            agent.skills.append(skill_name)
            console.print(f"[green]✔[/] Skill '{skill_name}' vinculado.")
            changed = True

    if changed:
        cli_context.save_app()
    else:
        console.print("[dim]No se realizaron cambios.[/]")


@agents.command("list")
def agents_list():
    """Lista todos los agentes de la app."""
    daedalus_app = cli_context.app
    if not daedalus_app.agents:
        console.print("[dim]No hay agentes definidos en esta app.[/]")
        return
    console.print(f"[bold]Agentes ({len(daedalus_app.agents)}):[/]")
    for agent in daedalus_app.agents:
        extras = []
        if agent.model_preset:
            extras.append(f"preset={agent.model_preset}")
        if agent.tools:
            extras.append(f"tools={','.join(agent.tools)}")
        if agent.sub_agents:
            extras.append(f"subs={','.join(agent.sub_agents)}")
        if agent.agent_tools:
            extras.append(f"agent-tools={','.join(agent.agent_tools)}")
        model_str = f" {agent.model}" if agent.model else ""
        extras_str = f"  [dim]({'; '.join(extras)})[/]" if extras else ""
        console.print(f"  • [bold]{agent.name}[/] ({agent.role.value}){model_str}{extras_str}")


@agents.command("remove")
@click.argument("name")
@click.option("--yes", "-y", is_flag=True, help="Confirmar eliminación sin preguntar")
def agents_remove(name: str, yes: bool):
    """Elimina un agente de la app."""
    daedalus_app = cli_context.app

    if daedalus_app.get_agent(name) is None:
        console.print(f"[yellow]⚠[/] Agente '{name}' no encontrado.")
        return

    if not yes:
        console.print(f"[yellow]⚠[/] Esto eliminará el agente '[bold]{name}[/]' y todas sus referencias.")
        if not click.confirm("¿Estás seguro?"):
            console.print("[dim]Cancelado.[/]")
            return

    daedalus_app.remove_agent(name)
    cli_context.save_app()
    console.print(f"[green]✔[/] Agente '{name}' eliminado.")


@agents.command("edit")
@click.argument("name")
@click.option("--role", "-r", default=None, type=click.Choice(["worker", "coordinator"]), help="Nuevo rol")
@click.option("--model", "-m", default=None, help="Nuevo modelo fundacional")
@click.option("--prompt", "-p", default=None, help="Nuevo system prompt (o ruta a archivo .txt)")
@click.option("--description", "-d", default=None, help="Nueva descripción")
@click.option("--preset", default=None, help="Nuevo model preset")
def agents_edit(
    name: str,
    role: str | None,
    model: str | None,
    prompt: str | None,
    description: str | None,
    preset: str | None,
):
    """Modifica un agente existente."""
    daedalus_app = cli_context.app
    agent = daedalus_app.get_agent(name)

    if agent is None:
        console.print(f"[red]✖[/] Agente '{name}' no encontrado.")
        return

    changed = False
    if role is not None:
        from daedalus.schema.agent import AgentRole
        agent.role = AgentRole(role)
        changed = True
    if model is not None:
        agent.model = model
        changed = True
    if prompt is not None:
        resolved, _ = _resolve_prompt(prompt)
        agent.system_prompt = resolved
        changed = True
    if description is not None:
        agent.description = description
        changed = True
    if preset is not None:
        agent.model_preset = preset
        changed = True

    if changed:
        cli_context.save_app()
        console.print(f"[green]✔[/] Agente '{name}' actualizado.")
    else:
        console.print("[dim]No se realizaron cambios (especifica al menos una opción).[/]")


@agents.command("detach")
@click.argument("name")
@click.option("--tools", "-t", multiple=True, help="Herramientas a desvincular (puede repetirse)")
@click.option("--memories", "-m", multiple=True, help="Memorias a desvincular (puede repetirse)")
@click.option("--sub-agents", "-s", multiple=True, help="Sub-agentes a desvincular (puede repetirse)")
@click.option("--agent-tools", multiple=True, help="Agentes AgentTool a desvincular (puede repetirse)")
@click.option("--skills", multiple=True, help="Skills a desvincular (puede repetirse)")
def agents_detach(
    name: str,
    tools: tuple[str],
    memories: tuple[str],
    sub_agents: tuple[str],
    agent_tools: tuple[str],
    skills: tuple[str],
):
    """Desvincula recursos de un agente."""
    daedalus_app = cli_context.app
    agent = daedalus_app.get_agent(name)

    if agent is None:
        console.print(f"[red]✖[/] Agente '{name}' no encontrado.")
        return

    changed = False
    for tool_name in tools:
        if agent.remove_tool(tool_name):
            console.print(f"[green]✔[/] Tool '{tool_name}' desvinculada.")
            changed = True
    for memory_name in memories:
        if agent.remove_memory(memory_name):
            console.print(f"[green]✔[/] Memoria '{memory_name}' desvinculada.")
            changed = True
    for sub_agent_name in sub_agents:
        if agent.remove_sub_agent(sub_agent_name):
            console.print(f"[green]✔[/] Sub-agente '{sub_agent_name}' desvinculado.")
            changed = True
    for agent_tool_name in agent_tools:
        if agent.remove_agent_tool(agent_tool_name):
            console.print(f"[green]✔[/] Agente '{agent_tool_name}' desvinculado como AgentTool.")
            changed = True
    for skill_name in skills:
        if agent.remove_skill(skill_name):
            console.print(f"[green]✔[/] Skill '{skill_name}' desvinculado.")
            changed = True

    if changed:
        cli_context.save_app()
    else:
        console.print("[dim]No se realizaron cambios.[/]")


__all__ = ["agents"]
