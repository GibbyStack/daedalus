from __future__ import annotations

from daedalus.schema.agent import Agent, AgentRole
from daedalus.schema.app import DaedalusApp
from daedalus.schema.planning import PlanningStrategy
from daedalus.schema.project import DaedalusProject
from daedalus.schema.state import StateFieldType
from daedalus.schema.workflow import Edge as WorkflowEdge
from daedalus.schema.workflow import EdgeType


def _get_model_expr(agent: Agent, project: DaedalusProject) -> str:
    if agent.model_preset:
        preset = project.get_model_preset(agent.model_preset)
        if preset and preset.provider.value not in ("gemini", "gemini_vertex"):
            model_id = f"{preset.provider.value}/{preset.model}"
            return f'LiteLlm(model="{model_id}")'
        elif preset:
            return f'"{preset.model}"'
    if agent.model in ("gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash-exp"):
        return f'"{agent.model}"'
    return f'LiteLlm(model="{agent.model}")'


def _needs_lite_llm(agent: Agent, project: DaedalusProject) -> bool:
    expr = _get_model_expr(agent, project)
    return "LiteLlm" in expr


def _to_varname(name: str) -> str:
    return name.replace("-", "_")


def _escape_string(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _sanitize_agent_name(name: str) -> str:
    return name.replace("-", "_").replace(" ", "_")


def _condition_if_line(
    ce: WorkflowEdge, app: DaedalusApp
) -> tuple[str | None, str | None]:
    """Genera la línea de comparación tipada para una condición equals."""
    cond = ce.condition
    if not cond or cond.operator.value != "equals" or cond.value is None:
        return None, None
    field = cond.field
    value = cond.value
    field_type = next((f.type for f in app.state.fields if f.name == field), None)
    if field_type == StateFieldType.BOOL:
        if value in ("true", "True"):
            return f'    if ctx.state.get("{field}") is True:', value
        if value in ("false", "False"):
            return f'    if ctx.state.get("{field}") is False:', value
    if field_type in (StateFieldType.INT, StateFieldType.FLOAT):
        return f'    if ctx.state.get("{field}") == {value}:', value
    return f'    if ctx.state.get("{field}") == "{value}":', value


def _state_class_name(app_name: str) -> str:
    parts = app_name.replace("-", " ").replace("_", " ").split()
    return "".join(p.capitalize() for p in parts) + "State"


def _python_default(value) -> str:
    if isinstance(value, str):
        return f'"{value}"'
    return repr(value)


def _find_join_targets(app: DaedalusApp) -> set[str]:
    incoming: dict[str, int] = {}
    for edge in app.workflow.edges:
        if edge.type in (EdgeType.DIRECT, EdgeType.PARALLEL):
            incoming[edge.to_agent] = incoming.get(edge.to_agent, 0) + 1
    return {target for target, count in incoming.items() if count > 1}


def generate_adk_app(app: DaedalusApp, project: DaedalusProject) -> list[tuple[str, str]]:
    files: list[tuple[str, str]] = []

    entry = app.workflow.entry_point or (app.agents[0].name if app.agents else "root")
    slug = app.name.replace("-", "_")
    agent_dir = f"agent_{slug}"

    files.append((f"{agent_dir}/__init__.py", ""))

    agent_code = _generate_agent_module(app, project, entry, slug)
    files.append((f"{agent_dir}/agent.py", agent_code))

    server_code = _generate_server(app)
    files.append(("server.py", server_code))

    return files


def _generate_agent_module(app: DaedalusApp, project: DaedalusProject, entry: str, slug: str) -> str:
    lines: list[str] = []

    imports: set[str] = set()
    has_mcp = bool(_collect_mcp_tools(app, project))
    uses_lite_llm = any(_needs_lite_llm(a, project) for a in app.agents)
    has_workflow = bool(app.workflow.edges)
    has_conditional = any(e.type == EdgeType.CONDITIONAL for e in app.workflow.edges)
    has_parallel = any(e.type == EdgeType.PARALLEL for e in app.workflow.edges)
    join_targets = _find_join_targets(app) if has_workflow else set()
    state_class = _state_class_name(app.name) if has_workflow and app.state.fields else None
    has_skill_state_keys = bool(state_class) and _has_agent_skills(app)
    workflow_nodes = {e.from_agent for e in app.workflow.edges} | {
        e.to_agent for e in app.workflow.edges
    }
    single_turn_agents = workflow_nodes - {entry}

    planner_agents: set[str] = set()
    uses_built_in_planner = False
    if app.planning and app.planning.enabled:
        uses_built_in_planner = app.planning.strategy == PlanningStrategy.BUILT_IN
        coordinators = {a.name for a in app.agents if a.role == AgentRole.COORDINATOR}
        planner_agents = coordinators or {entry}

    imports.add("from google.adk.agents import LlmAgent")
    if uses_lite_llm:
        imports.add("from google.adk.models.lite_llm import LiteLlm")
    app_context = app.context
    if app_context is not None and app_context.compress_enabled:
        imports.add("from google.adk.apps.app import App, EventsCompactionConfig")
    else:
        imports.add("from google.adk.apps.app import App")
    if app_context is not None and app_context.cache_enabled:
        imports.add("from google.adk.agents.context_cache_config import ContextCacheConfig")
    if (
        app_context is not None
        and app_context.compress_enabled
        and app_context.summarizer_enabled
    ):
        entry_agent = app.get_agent(entry)
        entry_model = _get_model_expr(entry_agent, project) if entry_agent else None
        if entry_model and "LiteLlm" in entry_model:
            imports.add("from google.adk.apps.llm_event_summarizer import LlmEventSummarizer")
    if has_mcp:
        imports.add("from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset")
        imports.add("from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams")
    if _has_agent_sub_agents(app) or _has_agent_tools(app):
        imports.add("from google.adk.tools.agent_tool import AgentTool")
    if _has_agent_skills(app):
        imports.add("from pathlib import Path")
        imports.add("from google.adk.skills import load_skill_from_dir")
        imports.add("from google.adk.tools.skill_toolset import SkillToolset")
    if _has_generate_content_config(app, project) or uses_built_in_planner:
        imports.add("from google.genai import types")
    if planner_agents:
        if uses_built_in_planner:
            imports.add("from google.adk.planners.built_in_planner import BuiltInPlanner")
        else:
            imports.add("from google.adk.planners.plan_re_act_planner import PlanReActPlanner")
    if has_workflow:
        imports.add("from google.adk.workflow import Workflow, Edge, DEFAULT_ROUTE")
        imports.add("from google.adk.workflow import START")
    if join_targets:
        imports.add("from google.adk.workflow import JoinNode")
    if has_conditional:
        imports.add("from google.adk.events import Event")
    if state_class:
        if any(f.default is not None for f in app.state.fields):
            imports.add("from pydantic import BaseModel, Field")
        else:
            imports.add("from pydantic import BaseModel")
    if has_skill_state_keys:
        imports.add("from pydantic.fields import FieldInfo")

    for imp in sorted(imports):
        lines.append(imp)
    lines.append("")
    lines.append("")

    mcp_vars = _generate_mcp_vars(app, project)
    lines.extend(mcp_vars)
    if mcp_vars:
        lines.append("")

    if _has_agent_skills(app):
        lines.append("SKILLS_DIR = Path(__file__).parent / \"skills\"")
        lines.append("")
        for agent in _topological_agents(app):
            if not agent.skills:
                continue
            var_name = _sanitize_agent_name(agent.name)
            skill_refs = ", ".join(
                f'load_skill_from_dir(SKILLS_DIR / "{skill}")' for skill in agent.skills
            )
            lines.append(f"_skill_toolset_{var_name} = SkillToolset(")
            lines.append("    skills=[")
            lines.append(f"        {skill_refs},")
            lines.append("    ],")
            lines.append(")")
            lines.append("")

    for agent in _topological_agents(app):
        var_name = _sanitize_agent_name(agent.name)
        model_expr = _get_model_expr(agent, project)
        prompt = _escape_string(agent.system_prompt)

        lines.append(f"{var_name} = LlmAgent(")
        lines.append(f"    model={model_expr},")
        lines.append(f'    name="{agent.name}",')

        if agent.name in single_turn_agents:
            lines.append('    mode="single_turn",')

        if agent.description:
            lines.append(f'    description="{_escape_string(agent.description)}",')

        lines.append("    instruction=")
        lines.append(f'        """{prompt}""",')

        preset = project.get_model_preset(agent.model_preset) if agent.model_preset else None
        config_parts: list[str] = []
        if preset and preset.temperature is not None:
            config_parts.append(f"        temperature={preset.temperature},")
        if preset and preset.max_output_tokens:
            config_parts.append(f"        max_output_tokens={preset.max_output_tokens},")
        if config_parts:
            lines.append("    generate_content_config=types.GenerateContentConfig(")
            lines.extend(config_parts)
            lines.append("    ),")

        tool_refs = _build_tool_refs(agent, project, app)

        if tool_refs:
            items = ", ".join(tool_refs)
            lines.append(f"    tools=[{items}],")

        if agent.sub_agents:
            sub_vars = [_sanitize_agent_name(s) for s in agent.sub_agents]
            items = ", ".join(sub_vars)
            lines.append(f"    sub_agents=[{items}],")

        if has_conditional and any(
            e.from_agent == agent.name and e.type == EdgeType.CONDITIONAL
            for e in app.workflow.edges
        ):
            field = next(e.condition.field for e in app.workflow.edges
                         if e.from_agent == agent.name and e.condition)
            lines.append(f'    output_key="{field}",')
            field_type = next(
                (f.type for f in app.state.fields if f.name == field), None
            )
            if field_type == StateFieldType.BOOL:
                lines.append("    output_schema=bool,")
            elif field_type == StateFieldType.INT:
                lines.append("    output_schema=int,")
            elif field_type == StateFieldType.FLOAT:
                lines.append("    output_schema=float,")

        if agent.name in planner_agents:
            if uses_built_in_planner:
                lines.append(
                    "    planner=BuiltInPlanner(thinking_config=types.ThinkingConfig("
                )
                lines.append("        include_thoughts=True,")
                lines.append("        thinking_budget=-1,")
                lines.append("    )),")
            else:
                lines.append("    planner=PlanReActPlanner(),")

        lines.append(")")
        lines.append("")

    if has_workflow:
        if state_class:
            lines.extend(_generate_state_schema_lines(app))
            for agent in app.agents:
                if agent.skills:
                    lines.append(
                        f'{state_class}.model_fields["_adk_activated_skill_{agent.name}"] = '
                        "FieldInfo(annotation=list | None)"
                    )
            if has_skill_state_keys:
                lines.append("")
        lines.extend(
            _generate_workflow_graph(
                app, project, entry, has_conditional, has_parallel, join_targets, state_class
            )
        )
    else:
        entry_var = _sanitize_agent_name(entry)
        lines.append(f"root_agent = {entry_var}")
        lines.append("")

    lines.extend(_generate_app_wrapper_lines(app, slug, entry, project))

    return "\n".join(lines)


def _generate_app_wrapper_lines(
    app: DaedalusApp, slug: str, entry: str, project: DaedalusProject
) -> list[str]:
    context = app.context
    configs: list[str] = []
    if context is not None and context.compress_enabled:
        compaction_lines = ["    events_compaction_config=EventsCompactionConfig("]
        if context.has_token_trigger():
            compaction_lines.append(f"        token_threshold={context.token_threshold},")
            compaction_lines.append(
                f"        event_retention_size={context.event_retention_size},"
            )
        if context.has_sliding_trigger():
            compaction_lines.append(f"        compaction_interval={context.compaction_interval},")
            compaction_lines.append(f"        overlap_size={context.overlap_size},")
        if context.summarizer_enabled:
            entry_agent = app.get_agent(entry)
            entry_model = _get_model_expr(entry_agent, project) if entry_agent else None
            if entry_model and "LiteLlm" in entry_model:
                compaction_lines.append("        summarizer=LlmEventSummarizer(")
                compaction_lines.append(f"            llm={entry_model},")
                compaction_lines.append("        ),")
        compaction_lines.append("    ),")
        configs.append("\n".join(compaction_lines))
    if context is not None and context.cache_enabled:
        configs.append(
            "    context_cache_config=ContextCacheConfig(\n"
            f"        ttl_seconds={context.cache_ttl_minutes * 60},\n"
            "    ),"
        )
    lines: list[str] = [
        "app = App(",
        f'    name="agent_{slug}",',
        "    root_agent=root_agent,",
    ]
    lines.extend(configs)
    lines.append(")")
    lines.append("")
    return lines


def _generate_state_schema_lines(app: DaedalusApp) -> list[str]:
    class_name = _state_class_name(app.name)
    lines: list[str] = [
        f"class {class_name}(BaseModel):",
        f'    """Estado tipado del grafo de {app.name}."""',
    ]
    for field in app.state.fields:
        type_str = field.to_adk_type()
        if field.default is not None:
            lines.append(
                f"    {field.name}: {type_str} = Field(default={_python_default(field.default)})"
            )
        else:
            lines.append(f"    {field.name}: {type_str} | None = None")
    lines.append("")
    return lines


def _generate_workflow_graph(
    app: DaedalusApp,
    _project: DaedalusProject,
    entry: str,
    has_conditional: bool,
    has_parallel: bool,
    join_targets: set[str],
    state_class: str | None,
) -> list[str]:
    lines: list[str] = []
    edges = app.workflow.edges

    direct_edges: list[WorkflowEdge] = []
    conditional_edges: list[WorkflowEdge] = []
    parallel_edges: list[WorkflowEdge] = []

    for edge in edges:
        if edge.type == EdgeType.CONDITIONAL:
            conditional_edges.append(edge)
        elif edge.type == EdgeType.PARALLEL:
            parallel_edges.append(edge)
        else:
            direct_edges.append(edge)

    if has_conditional:
        cond_origins = {ce.from_agent for ce in conditional_edges}
        has_direct_fallback = any(
            de.from_agent in cond_origins for de in direct_edges
        )
        has_iterations_field = any(
            f.name == "iterations" and f.type == StateFieldType.INT
            for f in app.state.fields
        )
        max_iterations = app.workflow.max_iterations
        lines.append("")
        lines.append("")
        lines.append("def _latest_user_message(ctx):")
        lines.append('    """Latest user message from the session."""')
        lines.append("    for event in reversed(ctx.session.events or []):")
        lines.append(
            '        if event.author == "user" and event.content and event.content.parts:'
        )
        lines.append(
            '            text = "".join(p.text for p in event.content.parts if p.text)'
        )
        lines.append("            if text:")
        lines.append("                return text")
        lines.append("    return None")
        lines.append("")
        lines.append("")
        lines.append("def _route_dispatch(ctx, node_input):")
        lines.append('    """Dispatch based on state fields."""')
        lines.append("    user_message = _latest_user_message(ctx)")
        if has_iterations_field:
            lines.append("    iterations = int(ctx.state.get(\"iterations\") or 0) + 1")
            lines.append('    ctx.state["iterations"] = iterations')
        for ce in conditional_edges:
            if_line, route_value = _condition_if_line(ce, app)
            if if_line and route_value:
                if has_iterations_field:
                    if_line = if_line.rstrip(":") + f" and iterations < {max_iterations}:"
                lines.append(if_line)
                lines.append(
                    f'        return Event(route="{route_value}", output=user_message)'
                )
        lines.append('    return Event(route="default", output=user_message)')
        lines.append("")

        if not has_direct_fallback:
            lines.append("")
            lines.append("def _end_node(ctx, node_input):")
            lines.append('    """Nodo terminal del workflow."""')
            lines.append("    return node_input")
            lines.append("")

    if join_targets:
        lines.append("")
        for target in sorted(join_targets):
            join_var = f"join_{_sanitize_agent_name(target)}"
            lines.append(f'{join_var} = JoinNode(name="{join_var}")')
        lines.append("")

    lines.append("")
    lines.append("root_agent = Workflow(")
    lines.append(f'    name="{_sanitize_agent_name(app.name)}_workflow",')
    if state_class:
        lines.append(f"    state_schema={state_class},")
    lines.append("    edges=[")

    if not has_conditional and not has_parallel:
        chain = _build_chain(direct_edges, entry)
        lines.append(f"        ({chain}),")
    elif not has_conditional and has_parallel:
        lines.append(f"        (START, {_sanitize_agent_name(entry)}),")
        for pe in parallel_edges:
            from_var = _sanitize_agent_name(pe.from_agent)
            to_var = _sanitize_agent_name(pe.to_agent)
            lines.append(f"        Edge(from_node={from_var}, to_node={to_var}),")
        for de in direct_edges:
            from_var = _sanitize_agent_name(de.from_agent)
            if de.to_agent in join_targets:
                to_ref = f"join_{_sanitize_agent_name(de.to_agent)}"
            else:
                to_ref = _sanitize_agent_name(de.to_agent)
            lines.append(f"        Edge(from_node={from_var}, to_node={to_ref}),")
        for target in sorted(join_targets):
            join_var = f"join_{_sanitize_agent_name(target)}"
            to_var = _sanitize_agent_name(target)
            lines.append(f"        ({join_var}, {to_var}),")
    else:
        cond_origins = {ce.from_agent for ce in conditional_edges}
        standalone_direct = [de for de in direct_edges if de.from_agent not in cond_origins]

        if standalone_direct or not direct_edges:
            if standalone_direct:
                chain = _build_chain(standalone_direct, entry)
            else:
                chain = f"START, {_sanitize_agent_name(entry)}"
            chain += ", _route_dispatch"
            lines.append(f"        ({chain}),")
        else:
            chain = f"START, {_sanitize_agent_name(entry)}, _route_dispatch"
            lines.append(f"        ({chain}),")

        if conditional_edges:
            lines.append("        (_route_dispatch,")
            routing_map_lines = _build_routing_map(conditional_edges, direct_edges)
            for rml in routing_map_lines:
                lines.append("    " + rml)
            lines.append("        ),")

        if parallel_edges:
            for pe in parallel_edges:
                dest_var = _sanitize_agent_name(pe.to_agent)
                origin_var = _sanitize_agent_name(pe.from_agent)
                lines.append(f"        Edge(from_node={origin_var}, to_node={dest_var}),")

    lines.append("    ],")
    lines.append(")")
    lines.append("")

    return lines


def _build_chain(direct_edges: list[WorkflowEdge], entry: str) -> str:
    adjacency: dict[str, str] = {}
    for edge in direct_edges:
        adjacency[edge.from_agent] = edge.to_agent

    chain_parts = ["START"]
    current = entry
    visited: set[str] = set()
    while current is not None:
        if current in visited:
            break
        visited.add(current)
        chain_parts.append(_sanitize_agent_name(current))
        current = adjacency.get(current)

    return ", ".join(chain_parts)


def _build_routing_map(
    conditional_edges: list[WorkflowEdge],
    direct_edges: list[WorkflowEdge],
) -> list[str]:
    lines: list[str] = []
    lines.append("        {")
    for ce in conditional_edges:
        dest_var = _sanitize_agent_name(ce.to_agent)
        if ce.condition and ce.condition.value:
            lines.append(f'            "{ce.condition.value}": {dest_var},')

    conditional_origins = {ce.from_agent for ce in conditional_edges}
    default_dest = None
    for de in direct_edges:
        if de.from_agent in conditional_origins:
            default_dest = _sanitize_agent_name(de.to_agent)
            break

    if default_dest:
        lines.append(f"            DEFAULT_ROUTE: {default_dest},")
    else:
        lines.append("            DEFAULT_ROUTE: _end_node,")
    lines.append("        },")
    return lines


def _collect_mcp_tools(app: DaedalusApp, project: DaedalusProject) -> dict[str, int]:
    tool_sets: dict[str, int] = {}
    for agent in app.agents:
        for tool_name in agent.tools:
            ts = project.get_tool_set(tool_name)
            if ts and ts.source == "openapi" and ts.endpoints:
                if tool_name not in tool_sets:
                    tool_sets[tool_name] = len(tool_sets)
    return tool_sets


def _generate_mcp_vars(app: DaedalusApp, project: DaedalusProject) -> list[str]:
    lines: list[str] = []
    tool_sets = _collect_mcp_tools(app, project)
    for ts_name, idx in tool_sets.items():
        ts = project.get_tool_set(ts_name)
        port = ts.docker_port or (8080 + idx)
        var_name = f"_mcp_{_sanitize_agent_name(ts_name)}"
        lines.append(f"{var_name} = MCPToolset(")
        lines.append("    connection_params=StreamableHTTPConnectionParams(")
        lines.append(f'        url="http://{ts_name}:{port}/mcp",')
        lines.append("        timeout=30.0,")
        lines.append("        sse_read_timeout=300.0,")
        lines.append("    ),")
        lines.append(")")
    return lines


def _has_agent_sub_agents(app: DaedalusApp) -> bool:
    for agent in app.agents:
        if agent.sub_agents:
            return True
    return False


def _has_agent_tools(app: DaedalusApp) -> bool:
    for agent in app.agents:
        if agent.agent_tools:
            return True
    return False


def _has_agent_skills(app: DaedalusApp) -> bool:
    for agent in app.agents:
        if agent.skills:
            return True
    return False


def _topological_agents(app: DaedalusApp) -> list[Agent]:
    """Ordena agentes de modo que sub-agentes y agent_tools se emitan antes que sus padres."""
    by_name = {a.name: a for a in app.agents}
    visited: set[str] = set()
    ordered: list[Agent] = []

    def visit(agent: Agent) -> None:
        if agent.name in visited:
            return
        visited.add(agent.name)
        for dep_name in agent.sub_agents + agent.agent_tools:
            dep = by_name.get(dep_name)
            if dep is not None:
                visit(dep)
        ordered.append(agent)

    for agent in app.agents:
        visit(agent)
    return ordered


def _has_generate_content_config(app: DaedalusApp, project: DaedalusProject) -> bool:
    for agent in app.agents:
        if agent.model_preset:
            preset = project.get_model_preset(agent.model_preset)
            if preset and (preset.temperature is not None or preset.max_output_tokens):
                return True
    return False


def _build_tool_refs(agent: Agent, project: DaedalusProject, app: DaedalusApp) -> list[str]:
    refs: list[str] = []
    for tool_name in agent.tools:
        if _is_mcp_tool(tool_name, project):
            var = f"_mcp_{_sanitize_agent_name(tool_name)}"
            refs.append(var)
        else:
            ts = project.get_tool_set(tool_name)
            if ts and ts.source_agent:
                sub_var = _sanitize_agent_name(ts.source_agent)
                refs.append(f"AgentTool(agent={sub_var})")
    for agent_tool_name in agent.agent_tools:
        refs.append(f"AgentTool(agent={_sanitize_agent_name(agent_tool_name)})")
    if agent.skills:
        refs.append(f"_skill_toolset_{_sanitize_agent_name(agent.name)}")
    return refs


def _is_mcp_tool(tool_name: str, project: DaedalusProject) -> bool:
    ts = project.get_tool_set(tool_name)
    return ts is not None and ts.source == "openapi" and bool(ts.endpoints)


def _generate_server(app: DaedalusApp) -> str:
    from daedalus.schema.session import SessionPersistence

    session_uri = _session_service_uri(app.session)
    normalize_pg = (
        app.session.persistence
        in (SessionPersistence.POSTGRESQL, SessionPersistence.CLOUD_SQL)
        and bool(session_uri)
    )
    session_var = ""
    if session_uri and session_uri.startswith("$"):
        env_key = session_uri[1:]
        session_var = (
            f'\nSESSION_SERVICE_URI = os.environ.get("{env_key}")'
        )
    elif session_uri:
        resolved = _normalize_postgres_url(session_uri) if normalize_pg else session_uri
        escaped = resolved.replace("\\", "\\\\").replace('"', '\\"')
        session_var = f'\nSESSION_SERVICE_URI = "{escaped}"'
    pg_normalization = (
        '\nif SESSION_SERVICE_URI and SESSION_SERVICE_URI.startswith("postgresql://"):'
        '\n    SESSION_SERVICE_URI = "postgresql+psycopg://"'
        ' + SESSION_SERVICE_URI[len("postgresql://"):]'
        if normalize_pg and session_uri.startswith("$")
        else ""
    )
    session_arg = (
        "    session_service_uri=SESSION_SERVICE_URI,\n" if session_var else ""
    )
    return f'''import os
import uvicorn
from google.adk.cli.fast_api import get_fast_api_app

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
{session_var}{pg_normalization}
app = get_fast_api_app(
    agents_dir=AGENT_DIR,
    allow_origins=["*"],
    web=True,
{session_arg})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)
'''


def _normalize_postgres_url(url: str) -> str:
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


def _session_service_uri(session) -> str | None:
    from daedalus.schema.session import SessionPersistence

    if session.persistence == SessionPersistence.IN_MEMORY:
        return "memory://"
    if session.persistence == SessionPersistence.SQLITE:
        return session.database_url or "sqlite:///data/sessions.db"
    if session.persistence in (
        SessionPersistence.POSTGRESQL,
        SessionPersistence.CLOUD_SQL,
    ):
        return session.database_url
    return None


__all__ = ["generate_adk_app"]
