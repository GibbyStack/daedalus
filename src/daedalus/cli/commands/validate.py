import click
from rich.console import Console

from daedalus.cli.context import cli_context

console = Console()


@click.command()
def validate():
    """Valida la arquitectura de la app antes del build."""
    daedalus_app = cli_context.app
    project = cli_context.project
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Entry point exists
    entry = daedalus_app.workflow.entry_point
    if entry and daedalus_app.get_agent(entry) is None:
        errors.append(f"Entry point '{entry}' no existe como agente.")

    # 2. All agents referenced in edges exist
    for edge in daedalus_app.workflow.edges:
        if daedalus_app.get_agent(edge.from_agent) is None:
            errors.append(
                f"Agente '{edge.from_agent}' referenciado en edge "
                f"{edge.from_agent}->{edge.to_agent} no existe."
            )
        if daedalus_app.get_agent(edge.to_agent) is None:
            errors.append(
                f"Agente '{edge.to_agent}' referenciado en edge "
                f"{edge.from_agent}->{edge.to_agent} no existe."
            )

    # 3. All tools referenced by agents exist in project
    project_tool_names = {ts.name for ts in project.tool_sets}
    for agent in daedalus_app.agents:
        for tool_name in agent.tools:
            if tool_name not in project_tool_names:
                errors.append(f"Agente '{agent.name}' referencia tool '{tool_name}' que no existe en el proyecto.")

    # 4. All sub-agents referenced exist
    agent_names = {a.name for a in daedalus_app.agents}
    for agent in daedalus_app.agents:
        for sub in agent.sub_agents:
            if sub not in agent_names:
                errors.append(f"Agente '{agent.name}' referencia sub-agente '{sub}' que no existe.")
            if sub == agent.name:
                errors.append(f"Agente '{agent.name}' se referencia a sí mismo como sub-agente.")
        for agent_tool in agent.agent_tools:
            if agent_tool not in agent_names:
                errors.append(f"Agente '{agent.name}' referencia agent-tool '{agent_tool}' que no existe.")
            if agent_tool == agent.name:
                errors.append(f"Agente '{agent.name}' se referencia a sí mismo como agent-tool.")

    # 5. All memories referenced by agents exist in project
    project_memory_names = {m.name for m in project.memories}
    for agent in daedalus_app.agents:
        for mem_name in agent.memories:
            if mem_name not in project_memory_names:
                errors.append(f"Agente '{agent.name}' referencia memoria '{mem_name}' que no existe en el proyecto.")

    # 6. All skills referenced by agents exist in app and project
    project_skill_names = {s.name for s in project.skills}
    app_skill_names = set(daedalus_app.skills)
    for app_skill in app_skill_names:
        if app_skill not in project_skill_names:
            errors.append(
                f"App referencia skill '{app_skill}' que no existe en el proyecto. "
                "Créalo con 'skills add' a nivel proyecto."
            )
    for agent in daedalus_app.agents:
        for skill_name in agent.skills:
            if skill_name not in app_skill_names:
                errors.append(
                    f"Agente '{agent.name}' referencia skill '{skill_name}' que no está "
                    "linkeado a la app. Usa 'skills link' primero."
                )

    # 7. All agents reachable from entry point
    if entry and not errors:
        reachable = set()
        stack = [entry]
        while stack:
            current = stack.pop()
            if current in reachable:
                continue
            if daedalus_app.get_agent(current) is None:
                continue
            reachable.add(current)
            current_agent = daedalus_app.get_agent(current)
            for sub in current_agent.sub_agents:
                stack.append(sub)
            for agent_tool in current_agent.agent_tools:
                stack.append(agent_tool)
            for edge in daedalus_app.workflow.edges:
                if edge.from_agent == current:
                    stack.append(edge.to_agent)
        unreachable = agent_names - reachable
        for name in unreachable:
            warnings.append(f"Agente '{name}' no es alcanzable desde el entry point '{entry}'.")

    # 8. Duplicate agent names
    seen = set()
    for agent in daedalus_app.agents:
        if agent.name in seen:
            errors.append(f"Nombre de agente duplicado: '{agent.name}'.")
        seen.add(agent.name)

    # 9. At least one agent defined
    if not daedalus_app.agents:
        warnings.append("No hay agentes definidos en esta app.")

    # 10. State fields referenced in conditions exist
    state_field_names = {f.name for f in daedalus_app.state.fields}
    # messages is always available
    state_field_names.add("messages")
    for edge in daedalus_app.workflow.edges:
        if edge.condition and edge.condition.field not in state_field_names:
            errors.append(
                f"Condición en edge {edge.from_agent}->{edge.to_agent} "
                f"referencia campo '{edge.condition.field}' que no existe en el state."
            )

    # 11. Session persistence backend supported by ADK
    unsupported_session_backends = {"redis", "firestore"}
    persistence = daedalus_app.session.persistence.value
    if persistence in unsupported_session_backends:
        warnings.append(
            f"Persistencia de sesión '{persistence}' no soportada por ADK 2.6.2 "
            "(backends disponibles: in_memory, sqlite, postgresql, cloud_sql). "
            "El build generará el servidor sin backend de sesión externo."
        )

    # 12. Database backends require a database_url
    if persistence in ("postgresql", "cloud_sql") and not daedalus_app.session.database_url:
        errors.append(
            f"Persistencia de sesión '{persistence}' requiere '--database-url' "
            "(ej. '$DATABASE_URL'). Usa 'session config' para configurarla."
        )

    # 13. Compaction trigger pairs (ADK exige pares completos)
    ctx_cfg = daedalus_app.context
    if ctx_cfg is not None and ctx_cfg.compress_enabled:
        token_set = (
            ctx_cfg.token_threshold is not None,
            ctx_cfg.event_retention_size is not None,
        )
        if any(token_set) and not all(token_set):
            errors.append(
                "Contexto: 'token_threshold' y 'event_retention_size' deben "
                "configurarse juntos (o ambos vacíos)."
            )
        sliding_set = (
            ctx_cfg.compaction_interval is not None,
            ctx_cfg.overlap_size is not None,
        )
        if any(sliding_set) and not all(sliding_set):
            errors.append(
                "Contexto: 'compaction_interval' y 'overlap_size' deben "
                "configurarse juntos (o ambos vacíos)."
            )
        if not ctx_cfg.has_token_trigger() and not ctx_cfg.has_sliding_trigger():
            errors.append(
                "Contexto: compresión activa requiere al menos un trigger "
                "(token_threshold+event_retention_size o compaction_interval+overlap_size)."
            )

    # Output
    if not errors and not warnings:
        console.print("[green]✔[/] App válida — sin errores ni advertencias.")
        return

    if errors:
        console.print(f"\n[bold red]Errores ({len(errors)}):[/]")
        for err in errors:
            console.print(f"  [red]✖[/] {err}")

    if warnings:
        console.print(f"\n[bold yellow]Advertencias ({len(warnings)}):[/]")
        for warn in warnings:
            console.print(f"  [yellow]⚠[/] {warn}")

    if errors:
        console.print(f"\n[red]La app tiene {len(errors)} error(es). Corrígelos antes de hacer build.[/]")
    else:
        console.print("\n[green]La app es válida (solo advertencias). Puedes hacer build.[/]")


__all__ = ["validate"]
