
import shutil

import click
from rich.console import Console

from daedalus.cli.context import DEFAULT_PROJECTS_PATH, WORKSPACE_PATH, cli_context
from daedalus.serialization import init_project, save_workspace

console = Console()


@click.command()
@click.argument("name")
def init(name: str):
    """Crea un nuevo proyecto Daedalus."""
    project_dir = DEFAULT_PROJECTS_PATH / name

    if project_dir.exists():
        console.print(f"[red]✖[/] El directorio '{project_dir}' ya existe.")
        return

    project_dir.mkdir(parents=True, exist_ok=True)
    project, _ = init_project(name, project_dir)

    try:
        ws = cli_context.workspace
        try:
            ws.add_project(name, str(project_dir))
            save_workspace(ws, WORKSPACE_PATH)
            registered = True
        except ValueError:
            registered = False
    except RuntimeError:
        registered = False

    console.print(f"[green]✔[/] Proyecto '{name}' inicializado en {project_dir}")
    console.print("[green]✔[/] .daedalus/project.json generado")
    console.print("[green]✔[/] Directorios creados: [dim]apps/[/], [dim]build/[/]")
    if registered:
        console.print(f"[green]✔[/] Registrado en [dim]{WORKSPACE_PATH}[/]")


@click.command()
@click.option("--app", "-a", default=None, help="Mostrar estado de una app específica")
def status(app: str | None):
    """Muestra el estado actual del proyecto."""
    try:
        project = cli_context.project
    except RuntimeError:
        console.print("[yellow]⚠[/] No se encontró un proyecto Daedalus en este directorio.")
        console.print("   Ejecuta [bold]daedalus init <nombre>[/] o usa [bold]-p <proyecto>[/].")
        return

    console.print(f"[bold]Proyecto:[/] {project.name}")
    if project.description:
        console.print(f"  [dim]{project.description}[/]")
    console.print(f"  Ruta: {cli_context.project_dir}")

    if app and app in project.apps:
        cli_context.set_app(app)
        daedalus_app = cli_context.app
        console.print(f"\n[bold]App: {daedalus_app.name}[/]")
        if daedalus_app.description:
            console.print(f"  [dim]{daedalus_app.description}[/]")
        console.print(f"  Target: {daedalus_app.target}")

        # Session
        session = daedalus_app.session
        console.print(f"  Sesión: {session.persistence.value}")
        if session.persistence.value != "in_memory" and session.database_url:
            console.print(f"    URL: [dim]{session.database_url}[/]")
            console.print(f"    Tabla: [dim]{session.table_name}[/]")

        # Global instruction
        if daedalus_app.global_instruction:
            gi = daedalus_app.global_instruction
            preview = gi[:100] + "..." if len(gi) > 100 else gi
            console.print(f'  Global instruction: [dim]"{preview}"[/]')

        # App-level configs (compacto, solo si están enabled o definidos)
        extras_config = []
        if daedalus_app.streaming and daedalus_app.streaming.enabled:
            extras_config.append(f"streaming={daedalus_app.streaming.mode.value}")
        if daedalus_app.grounding and daedalus_app.grounding.enabled:
            extras_config.append("grounding=google_search")
        if daedalus_app.artifacts and daedalus_app.artifacts.enabled:
            extras_config.append(f"artifacts={daedalus_app.artifacts.storage.value}")
        if daedalus_app.code_exec and daedalus_app.code_exec.enabled:
            extras_config.append(f"code_exec={daedalus_app.code_exec.language.value}")
        if daedalus_app.planning and daedalus_app.planning.enabled:
            extras_config.append(f"planning={daedalus_app.planning.strategy.value}")
        if daedalus_app.a2a and daedalus_app.a2a.enabled:
            extras_config.append(f"a2a={daedalus_app.a2a.mode.value}")
        if daedalus_app.evaluation and daedalus_app.evaluation.enabled:
            extras_config.append("evaluation")
        if extras_config:
            console.print(f"  Config: [dim]{', '.join(extras_config)}[/]")

        # Context (compresión / cache, por app)
        if daedalus_app.context is not None:
            ctx_cfg = daedalus_app.context
            ctx_parts = []
            if ctx_cfg.compress_enabled:
                triggers = []
                if ctx_cfg.has_token_trigger():
                    triggers.append(
                        f"token_threshold={ctx_cfg.token_threshold}/ret={ctx_cfg.event_retention_size}"
                    )
                if ctx_cfg.has_sliding_trigger():
                    triggers.append(
                        f"interval={ctx_cfg.compaction_interval}/overlap={ctx_cfg.overlap_size}"
                    )
                trigger_str = " + ".join(triggers) or "sin trigger"
                ctx_parts.append(
                    f"compresión({trigger_str}, summarizer={'on' if ctx_cfg.summarizer_enabled else 'off'})"
                )
            else:
                ctx_parts.append("sin compresión")
            if ctx_cfg.cache_enabled:
                ctx_parts.append(f"cache(ttl={ctx_cfg.cache_ttl_minutes}m)")
            console.print(f"  Contexto: [dim]{', '.join(ctx_parts)}[/]")

        # State
        state_count = len(daedalus_app.state.fields) + (
            1 if daedalus_app.state.messages_enabled else 0
        )
        if state_count:
            console.print(f"\n  [bold]State[/] ({state_count} campos):")
            if daedalus_app.state.messages_enabled:
                console.print("    • messages (List[BaseMessage], Add)")
            for field in daedalus_app.state.fields:
                reducer = field.reducer.value
                icon = "→" if reducer == "overwrite" else "+=" if reducer == "append" else "∪"
                console.print(f"    • {field.name} ({field.type.value}, {icon})")

        # Agents
        console.print(f"\n  [bold]Agentes[/] ({len(daedalus_app.agents)}):")
        for agent in daedalus_app.agents:
            extras = []
            if agent.model_preset:
                extras.append(f"preset={agent.model_preset}")
            if agent.tools:
                extras.append(f"tools={','.join(agent.tools)}")
            if agent.memories:
                extras.append(f"memories={','.join(agent.memories)}")
            if agent.sub_agents:
                extras.append(f"subs={','.join(agent.sub_agents)}")
            if agent.skills:
                extras.append(f"skills={','.join(agent.skills)}")
            model_str = f" {agent.model}" if agent.model else ""
            extras_str = f"  [dim]({'; '.join(extras)})[/]" if extras else ""
            console.print(f"    • [bold]{agent.name}[/] ({agent.role.value}){model_str}{extras_str}")

        # Skills (definiciones)
        if daedalus_app.skills:
            console.print(f"\n  [bold]Skills[/] ({len(daedalus_app.skills)}):")
            for name in daedalus_app.skills:
                skill = project.get_skill(name)
                desc = f" — [dim]{skill.description}[/]" if skill else " — [red]no existe en el proyecto[/]"
                console.print(f"    • {name}{desc}")

        # Callbacks
        if daedalus_app.callbacks:
            console.print(f"\n  [bold]Callbacks[/] ({len(daedalus_app.callbacks)}):")
            for cb in daedalus_app.callbacks:
                target = f" → agente '{cb.agent_name}'" if cb.agent_name else ""
                desc = f" — [dim]{cb.description}[/]" if cb.description else ""
                console.print(f"    • {cb.name} ({cb.point.value}){target}{desc}")

        # Workflow
        console.print("\n  [bold]Workflow[/]:")
        console.print(f"    Entry point: {daedalus_app.workflow.entry_point or 'no definido'}")
        if daedalus_app.workflow.edges:
            for edge in daedalus_app.workflow.edges:
                type_icon = "→" if str(edge.type) == "direct" else "?" if str(edge.type) == "conditional" else ""
                cond_info = ""
                if edge.condition:
                    cond_info = f"  [{edge.condition.field} {edge.condition.operator}"
                    if edge.condition.value:
                        cond_info += f" {edge.condition.value}"
                    cond_info += "]"
                console.print(f"    {edge.from_agent} {type_icon} {edge.to_agent}{cond_info}")
        if daedalus_app.workflow.interrupts:
            console.print(f"    Interrupts ({len(daedalus_app.workflow.interrupts)}):")
            for interrupt in daedalus_app.workflow.interrupts:
                when = "antes" if str(interrupt.interrupt_type) == "before_node" else "después"
                console.print(f"      ⊗ {interrupt.agent_name} ({when})")
    else:
        console.print(f"\n[bold]Apps[/] ({len(project.apps)}):")
        for app_name in project.apps:
            console.print(f"  • {app_name}")

    # Shared resources
    console.print("\n[bold]Recursos compartidos[/] del proyecto:")
    if project.model_presets:
        for mp in project.model_presets:
            console.print(f"  [dim]preset[/] {mp.name} → {mp.provider.value}/{mp.model} (temp={mp.temperature})")
    else:
        console.print("  [dim]model presets: 0[/]")

    if project.tool_sets:
        for ts in project.tool_sets:
            type_label = "agent-tool" if ts.is_agent_tool() else f"{ts.mode.value}"
            console.print(f"  [dim]tool[/] {ts.name} ({type_label})")
            if ts.source_path:
                console.print(f"        source: {ts.source_path}")
    else:
        console.print("  [dim]tool sets: 0[/]")

    if project.memories:
        for mem in project.memories:
            db_info = f" [{mem.vector_db.value}]" if mem.vector_db else ""
            console.print(f"  [dim]memory[/] {mem.name} ({mem.type.value}){db_info}")
    else:
        console.print("  [dim]memories: 0[/]")


@click.group()
def env():
    """Gestiona variables de entorno del proyecto."""


@env.command("add")
@click.argument("key")
@click.option("--required/--optional", default=False, help="Si la variable es requerida")
@click.option("--description", "-d", default=None, help="Descripción de la variable")
def env_add(key: str, required: bool, description: str | None):
    """Registra una variable de entorno en el proyecto."""
    from daedalus.schema.project import EnvironmentVariable

    project = cli_context.project

    for existing in project.environment:
        if existing.key == key:
            console.print(f"[yellow]⚠[/] La variable '{key}' ya existe.")
            return

    env_var = EnvironmentVariable(key=key, required=required, description=description)
    project.environment.append(env_var)
    cli_context.save_project()
    console.print(f"[green]✔[/] Variable de entorno '{key}' registrada{' (requerida)' if required else ''}.")


@env.command("remove")
@click.argument("key")
@click.option("--yes", "-y", is_flag=True, help="Confirmar eliminación sin preguntar")
def env_remove(key: str, yes: bool):
    """Elimina una variable de entorno del proyecto."""
    project = cli_context.project

    if project.get_env_var(key) is None:
        console.print(f"[yellow]⚠[/] Variable '{key}' no encontrada.")
        return

    if not yes:
        if not click.confirm(f"¿Eliminar la variable de entorno '{key}'?"):
            console.print("[dim]Cancelado.[/]")
            return

    project.remove_env_var(key)
    cli_context.save_project()
    console.print(f"[green]✔[/] Variable de entorno '{key}' eliminada.")


@click.group()
def context_group():
    """Configura compresión y cache de contexto (por app)."""


@context_group.command("config")
@click.option("--compress/--no-compress", default=None, help="Habilitar compresión de contexto")
@click.option("--token-threshold", type=int, default=None, help="Umbral de tokens del prompt para compactar")
@click.option("--retention-events", type=int, default=None, help="Eventos recientes sin compactar")
@click.option("--compaction-interval", type=int, default=None, help="Invocaciones para disparar sliding-window")
@click.option("--overlap-size", type=int, default=None, help="Invocaciones previas del rango compactado")
@click.option("--summarizer/--no-summarizer", default=None, help="Emitir LlmEventSummarizer explícito")
@click.option("--cache/--no-cache", default=None, help="Habilitar cache de contexto de modelo")
@click.option("--cache-ttl", type=int, default=None, help="TTL del cache en minutos")
def context_config(
    compress: bool | None,
    token_threshold: int | None,
    retention_events: int | None,
    compaction_interval: int | None,
    overlap_size: int | None,
    summarizer: bool | None,
    cache: bool | None,
    cache_ttl: int | None,
):
    """Configura la gestión de contexto de la app actual (usa -a <app>)."""
    from daedalus.schema.context import ContextConfig

    try:
        daedalus_app = cli_context.app
    except RuntimeError:
        console.print("[red]✖[/] Especifica una app con -a <app> para configurar su contexto.")
        return
    ctx = daedalus_app.context or ContextConfig()

    changed = False
    if compress is not None:
        ctx.compress_enabled = compress
        changed = True
    if token_threshold is not None:
        ctx.token_threshold = token_threshold
        changed = True
    if retention_events is not None:
        ctx.event_retention_size = retention_events
        changed = True
    if compaction_interval is not None:
        ctx.compaction_interval = compaction_interval
        changed = True
    if overlap_size is not None:
        ctx.overlap_size = overlap_size
        changed = True
    if summarizer is not None:
        ctx.summarizer_enabled = summarizer
        changed = True
    if cache is not None:
        ctx.cache_enabled = cache
        changed = True
    if cache_ttl is not None:
        ctx.cache_ttl_minutes = cache_ttl
        changed = True

    if changed:
        daedalus_app.context = ctx
        cli_context.save_app()
        triggers = []
        if ctx.has_token_trigger():
            triggers.append(f"token_threshold={ctx.token_threshold}/ret={ctx.event_retention_size}")
        if ctx.has_sliding_trigger():
            triggers.append(f"interval={ctx.compaction_interval}/overlap={ctx.overlap_size}")
        trigger_str = " + ".join(triggers) or "sin trigger configurado"
        console.print(
            f"[green]✔[/] Contexto configurado para '{cli_context.app_name}': "
            f"compresión={'on' if ctx.compress_enabled else 'off'} "
            f"({trigger_str}), summarizer={'on' if ctx.summarizer_enabled else 'off'}, "
            f"cache={'on' if ctx.cache_enabled else 'off'} "
            f"(ttl={ctx.cache_ttl_minutes}m)."
        )
    else:
        console.print("[dim]No se realizaron cambios (especifica al menos una opción).[/]")


@click.group()
def project():
    """Gestiona el proyecto actual (info, eliminar, renombrar)."""


@project.command("remove")
@click.option("--force", "-f", is_flag=True, help="Eliminar sin pedir confirmación")
def project_remove(force: bool):
    """Elimina el proyecto actual (borra directorio completo)."""
    project_dir = cli_context.project_dir

    if not force:
        console.print(f"[yellow]⚠[/] Esto eliminará todo el directorio: [bold]{project_dir}[/]")
        console.print("   Incluyendo .daedalus/, apps/, build/ y todo su contenido.")
        if not click.confirm("¿Estás seguro?"):
            console.print("[dim]Cancelado.[/]")
            return

    project_name = cli_context.project.name

    try:
        ws = cli_context.workspace
        ws.remove_project(project_name)
        cli_context.save_workspace()
    except RuntimeError:
        pass

    shutil.rmtree(project_dir)
    console.print(f"[green]✔[/] Proyecto '{project_name}' eliminado.")


__all__ = ["init", "status", "env", "project"]
