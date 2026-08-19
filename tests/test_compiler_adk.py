from pathlib import Path

from daedalus.compiler.adk_generator import generate_adk_app
from daedalus.schema.agent import Agent, AgentRole
from daedalus.schema.app import DaedalusApp
from daedalus.schema.context import ContextConfig
from daedalus.schema.planning import PlanningConfig, PlanningStrategy
from daedalus.schema.project import DaedalusProject
from daedalus.schema.session import SessionConfig, SessionPersistence
from daedalus.schema.state import GraphState, StateField, StateFieldType, StateReducer
from daedalus.schema.workflow import ConditionOperator, Edge, EdgeCondition, EdgeType, Workflow
from daedalus.serialization import load_apps_for_project, load_project

FIXTURES = Path(__file__).parent / "fixtures" / "solkos"


def _load_fixture_app(name: str) -> tuple[DaedalusProject, DaedalusApp]:
    project = load_project(FIXTURES / ".daedalus" / "project.json")
    apps = load_apps_for_project(FIXTURES)
    return project, apps[name]


def _adk_files(app, project) -> dict[str, str]:
    return dict(generate_adk_app(app, project))


def _make_scatter_app() -> DaedalusApp:
    agents = [
        Agent(name="coordinator", role=AgentRole.COORDINATOR, model="deepseek-chat",
              system_prompt="Divide la consulta en subtareas."),
        Agent(name="wallet_expert", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Consultas billeteras."),
        Agent(name="loan_expert", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Consultas préstamos."),
        Agent(name="receivable_expert", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Consultas cuentas por cobrar."),
        Agent(name="aggregator", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Consolida resultados."),
    ]
    return DaedalusApp(
        name="finanzas-scatter",
        agents=agents,
        state=GraphState(fields=[StateField(name="collected_results", type=StateFieldType.LIST,
                                            reducer=StateReducer.APPEND)]),
        workflow=Workflow(
            entry_point="coordinator",
            edges=[
                Edge(from_agent="coordinator", to_agent="wallet_expert", type=EdgeType.PARALLEL),
                Edge(from_agent="coordinator", to_agent="loan_expert", type=EdgeType.PARALLEL),
                Edge(from_agent="coordinator", to_agent="receivable_expert", type=EdgeType.PARALLEL),
                Edge(from_agent="wallet_expert", to_agent="aggregator"),
                Edge(from_agent="loan_expert", to_agent="aggregator"),
                Edge(from_agent="receivable_expert", to_agent="aggregator"),
            ],
        ),
    )


def _make_supervisor_app(strategy: PlanningStrategy = PlanningStrategy.REACT) -> DaedalusApp:
    agents = [
        Agent(name="supervisor", role=AgentRole.COORDINATOR, model="deepseek-chat",
              system_prompt="Coordinador maestro."),
        Agent(name="data_fetcher", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Obtiene datos."),
        Agent(name="data_analyst", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Analiza y decide."),
    ]
    return DaedalusApp(
        name="finanzas-supervisor",
        agents=agents,
        state=GraphState(fields=[
            StateField(name="goal_completed", type=StateFieldType.BOOL,
                       reducer=StateReducer.OVERWRITE, default=False),
            StateField(name="iterations", type=StateFieldType.INT,
                       reducer=StateReducer.OVERWRITE, default=0),
        ]),
        planning=PlanningConfig(enabled=True, strategy=strategy, max_steps=10),
        workflow=Workflow(
            entry_point="supervisor",
            edges=[
                Edge(from_agent="supervisor", to_agent="data_fetcher"),
                Edge(from_agent="data_fetcher", to_agent="data_analyst"),
                Edge(
                    from_agent="data_analyst", to_agent="supervisor",
                    type=EdgeType.CONDITIONAL,
                    condition=EdgeCondition(
                        field="goal_completed",
                        operator=ConditionOperator.EQUALS,
                        value="false",
                    ),
                ),
            ],
        ),
    )


class TestGenerateTaskFlow:
    def test_generates_agents_and_server(self):
        project, app = _load_fixture_app("task-flow")
        files = _adk_files(app, project)
        slug = app.name.replace("-", "_")
        agent_code = files[f"agent_{slug}/agent.py"]

        assert "from google.adk.agents import LlmAgent" in agent_code
        assert "triage_router = LlmAgent(" in agent_code
        assert "task_specialist = LlmAgent(" in agent_code
        assert "MCP" in agent_code or "_mcp_" in agent_code

        server_code = files["server.py"]
        assert "get_fast_api_app" in server_code

    def test_mcp_toolset_in_agents(self):
        project, app = _load_fixture_app("task-flow")
        files = _adk_files(app, project)
        slug = app.name.replace("-", "_")
        agent_code = files[f"agent_{slug}/agent.py"]
        assert "_mcp_cooler_mcp" in agent_code
        assert "MCPToolset" in agent_code
        assert "StreamableHTTPConnectionParams" in agent_code
        assert "8080" in agent_code

    def test_generate_content_config(self):
        project, app = _load_fixture_app("task-flow")
        files = _adk_files(app, project)
        slug = app.name.replace("-", "_")
        agent_code = files[f"agent_{slug}/agent.py"]
        assert "generate_content_config" in agent_code
        assert "temperature=0.2" in agent_code or "temperature=0.1" in agent_code

    def test_root_agent_export(self):
        project, app = _load_fixture_app("task-flow")
        files = _adk_files(app, project)
        slug = app.name.replace("-", "_")
        agent_code = files[f"agent_{slug}/agent.py"]
        assert "root_agent = " in agent_code


class TestGenerateAuditFlow:
    def test_mcp_toolset_in_telemetry_analyst(self):
        project, app = _load_fixture_app("audit-flow")
        files = _adk_files(app, project)
        slug = app.name.replace("-", "_")
        agent_code = files[f"agent_{slug}/agent.py"]
        assert "_mcp_iot_mcp_telemetry" in agent_code
        assert "MCPToolset" in agent_code

    def test_sub_agents(self):
        project, app = _load_fixture_app("audit-flow")
        files = _adk_files(app, project)
        slug = app.name.replace("-", "_")
        agent_code = files[f"agent_{slug}/agent.py"]
        assert "sub_agents" in agent_code
        assert "telemetry_analyst" in agent_code


class TestGenerateDiagFlow:
    def test_generates_mcp_toolset(self):
        project, app = _load_fixture_app("diag-flow")
        files = _adk_files(app, project)
        slug = app.name.replace("-", "_")
        agent_code = files[f"agent_{slug}/agent.py"]
        assert "_mcp_iot_mcp" in agent_code

    def test_interrupts_in_workflow(self):
        project, app = _load_fixture_app("diag-flow")
        assert len(app.workflow.interrupts) == 1
        assert app.workflow.interrupts[0].agent_name == "diag_operator"


class TestGenerateMinimal:
    def test_single_agent_no_tools(self):
        project = DaedalusProject(name="test")
        agent = Agent(
            name="simple_agent",
            role=AgentRole.WORKER,
            model="gemini-1.5-flash",
            system_prompt="Eres un asistente simple.",
        )
        app = DaedalusApp(
            name="simple",
            agents=[agent],
            workflow={"entry_point": "simple_agent", "edges": []},  # type: ignore[arg-type]
        )
        files = _adk_files(app, project)
        slug = "simple"
        agent_code = files[f"agent_{slug}/agent.py"]

        assert "simple_agent = LlmAgent(" in agent_code
        assert "LlmAgent" in agent_code

        server_code = files["server.py"]
        assert "get_fast_api_app" in server_code

    def test_agent_with_global_instruction(self):
        project = DaedalusProject(name="test")
        agent = Agent(
            name="helper",
            role=AgentRole.WORKER,
            model="gemini-1.5-flash",
            system_prompt="Eres util.",
        )
        app = DaedalusApp(
            name="helper_app",
            agents=[agent],
            global_instruction="Siempre responde en espanol.",
            workflow={"entry_point": "helper", "edges": []},  # type: ignore[arg-type]
        )
        files = _adk_files(app, project)
        slug = "helper_app"
        agent_code = files[f"agent_{slug}/agent.py"]
        assert "root_agent" in agent_code


class TestGenerateParallel:
    def test_fanout_edges_from_coordinator(self):
        project = DaedalusProject(name="finanzas")
        app = _make_scatter_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_scatter/agent.py"]

        assert "Edge(from_node=coordinator, to_node=wallet_expert)" in agent_code
        assert "Edge(from_node=coordinator, to_node=loan_expert)" in agent_code
        assert "Edge(from_node=coordinator, to_node=receivable_expert)" in agent_code
        assert "(START, coordinator)," in agent_code

    def test_join_node_for_fanin(self):
        project = DaedalusProject(name="finanzas")
        app = _make_scatter_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_scatter/agent.py"]

        assert "from google.adk.workflow import JoinNode" in agent_code
        assert 'join_aggregator = JoinNode(name="join_aggregator")' in agent_code
        assert "Edge(from_node=wallet_expert, to_node=join_aggregator)" in agent_code
        assert "Edge(from_node=loan_expert, to_node=join_aggregator)" in agent_code
        assert "Edge(from_node=receivable_expert, to_node=join_aggregator)" in agent_code
        assert "(join_aggregator, aggregator)," in agent_code

    def test_no_route_dispatch_without_conditional(self):
        project = DaedalusProject(name="finanzas")
        app = _make_scatter_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_scatter/agent.py"]

        assert "_route_dispatch" not in agent_code
        assert "from google.adk.events import Event" not in agent_code

    def test_state_schema_generated(self):
        project = DaedalusProject(name="finanzas")
        app = _make_scatter_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_scatter/agent.py"]

        assert "from pydantic import BaseModel" in agent_code
        assert "class FinanzasScatterState(BaseModel):" in agent_code
        assert "collected_results: list | None = None" in agent_code
        assert "state_schema=FinanzasScatterState," in agent_code


class TestGenerateChain:
    def test_chain_topology_independent_of_edge_order(self):
        project = DaedalusProject(name="finanzas")
        agents = [
            Agent(name="extractor", role=AgentRole.WORKER, model="gemini-1.5-flash",
                  system_prompt="Extrae datos."),
            Agent(name="analyzer", role=AgentRole.WORKER, model="gemini-1.5-flash",
                  system_prompt="Analiza datos."),
            Agent(name="reporter", role=AgentRole.WORKER, model="gemini-1.5-flash",
                  system_prompt="Genera reporte."),
        ]
        app = DaedalusApp(
            name="finanzas-chain",
            agents=agents,
            workflow=Workflow(
                entry_point="extractor",
                edges=[
                    Edge(from_agent="analyzer", to_agent="reporter"),
                    Edge(from_agent="extractor", to_agent="analyzer"),
                ],
            ),
        )
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_chain/agent.py"]

        assert "(START, extractor, analyzer, reporter)," in agent_code
        assert "_route_dispatch" not in agent_code


class TestGenerateSupervisorLoop:
    def test_loop_back_routing_map_with_end_node(self):
        project = DaedalusProject(name="finanzas")
        app = _make_supervisor_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_supervisor/agent.py"]

        assert "(START, supervisor, data_fetcher, data_analyst, _route_dispatch)," in agent_code
        assert '"false": supervisor,' in agent_code
        assert "DEFAULT_ROUTE: _end_node," in agent_code
        assert "def _end_node(ctx, node_input):" in agent_code

    def test_typed_bool_dispatch_comparison(self):
        project = DaedalusProject(name="finanzas")
        app = _make_supervisor_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_supervisor/agent.py"]

        assert 'if ctx.state.get("goal_completed") is False and iterations < 10:' in agent_code
        assert 'ctx.state.get("goal_completed") == "false"' not in agent_code

    def test_iterations_cap_default_10(self):
        project = DaedalusProject(name="finanzas")
        app = _make_supervisor_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_supervisor/agent.py"]

        assert 'iterations = int(ctx.state.get("iterations") or 0) + 1' in agent_code
        assert 'ctx.state["iterations"] = iterations' in agent_code
        assert "is False and iterations < 10:" in agent_code

    def test_iterations_cap_custom_value(self):
        project = DaedalusProject(name="finanzas")
        app = _make_supervisor_app()
        app.workflow.max_iterations = 5
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_supervisor/agent.py"]

        assert "is False and iterations < 5:" in agent_code

    def test_no_iterations_cap_without_field(self):
        project = DaedalusProject(name="finanzas")
        app = _make_supervisor_app()
        app.state = GraphState(fields=[])
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_supervisor/agent.py"]

        assert 'ctx.state["iterations"]' not in agent_code
        assert "iterations <" not in agent_code
        assert 'if ctx.state.get("goal_completed") == "false":' in agent_code

    def test_analyst_has_output_schema_bool(self):
        project = DaedalusProject(name="finanzas")
        app = _make_supervisor_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_supervisor/agent.py"]

        assert 'output_key="goal_completed",' in agent_code
        assert "output_schema=bool," in agent_code

    def test_state_schema_with_defaults(self):
        project = DaedalusProject(name="finanzas")
        app = _make_supervisor_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_supervisor/agent.py"]

        assert "goal_completed: bool = Field(default=False)" in agent_code
        assert "iterations: int = Field(default=0)" in agent_code

    def test_react_planner_on_coordinator(self):
        project = DaedalusProject(name="finanzas")
        app = _make_supervisor_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_supervisor/agent.py"]

        assert "from google.adk.planners.plan_re_act_planner import PlanReActPlanner" in agent_code
        assert "planner=PlanReActPlanner()," in agent_code

    def test_unsupported_strategy_not_in_enum(self):
        from daedalus.schema.planning import PlanningStrategy

        assert not hasattr(PlanningStrategy, "REFLEXION")
        assert not hasattr(PlanningStrategy, "TREE_OF_THOUGHTS")
        assert PlanningStrategy.BUILT_IN.value == "built_in"

    def test_built_in_planner_generated(self):
        project = DaedalusProject(name="finanzas")
        app = _make_supervisor_app(PlanningStrategy.BUILT_IN)
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_supervisor/agent.py"]

        assert "from google.adk.planners.built_in_planner import BuiltInPlanner" in agent_code
        assert "planner=BuiltInPlanner(thinking_config=types.ThinkingConfig(" in agent_code
        assert "include_thoughts=True," in agent_code
        assert "thinking_budget=-1," in agent_code
        assert "PlanReActPlanner" not in agent_code

    def test_plan_and_execute_generates_react_planner(self):
        project = DaedalusProject(name="finanzas")
        app = _make_supervisor_app(PlanningStrategy.PLAN_AND_EXECUTE)
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_supervisor/agent.py"]
        assert "planner=PlanReActPlanner()," in agent_code

    def test_conditional_fixture_uses_end_node_not_quoted_string(self):
        project, app = _load_fixture_app("task-flow")
        files = _adk_files(app, project)
        agent_code = files["agent_task_flow/agent.py"]
        assert "DEFAULT_ROUTE: _end_node," in agent_code
        assert 'DEFAULT_ROUTE: "' not in agent_code


def _make_skills_app() -> DaedalusApp:
    agents = [
        Agent(name="assistant", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Asistente principal."),
        Agent(name="report_generator", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Genera reportes."),
        Agent(name="budget_advisor", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Asesora en presupuesto."),
    ]
    agents[0].skills = ["loan-calculator", "budget-analyzer"]
    agents[0].agent_tools = ["report_generator"]
    agents[0].sub_agents = ["budget_advisor"]
    return DaedalusApp(
        name="finanzas-assistant",
        agents=agents,
        skills=["loan-calculator", "budget-analyzer"],
        workflow=Workflow(entry_point="assistant"),
    )


class TestGenerateSkillsAndAgentTools:
    def test_skill_toolset_generated(self):
        project = DaedalusProject(name="finanzas")
        app = _make_skills_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_assistant/agent.py"]

        assert "from google.adk.skills import load_skill_from_dir" in agent_code
        assert "from google.adk.tools.skill_toolset import SkillToolset" in agent_code
        assert 'SKILLS_DIR = Path(__file__).parent / "skills"' in agent_code
        assert "_skill_toolset_assistant = SkillToolset(" in agent_code
        assert 'load_skill_from_dir(SKILLS_DIR / "loan-calculator"),' in agent_code
        assert 'load_skill_from_dir(SKILLS_DIR / "budget-analyzer"),' in agent_code
        assert "_skill_toolset_assistant" in agent_code.split("tools=[")[1]

    def test_agent_tool_in_tools(self):
        project = DaedalusProject(name="finanzas")
        app = _make_skills_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_assistant/agent.py"]

        assert "AgentTool(agent=report_generator)" in agent_code
        assert "from google.adk.tools.agent_tool import AgentTool" in agent_code

    def test_sub_agents_keeps_transfer_mechanism(self):
        project = DaedalusProject(name="finanzas")
        app = _make_skills_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_assistant/agent.py"]

        assert "sub_agents=[budget_advisor]," in agent_code

    def test_topological_order_dependencies_first(self):
        project = DaedalusProject(name="finanzas")
        app = _make_skills_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_assistant/agent.py"]

        assistant_pos = agent_code.find("assistant = LlmAgent(")
        report_pos = agent_code.find("report_generator = LlmAgent(")
        budget_pos = agent_code.find("budget_advisor = LlmAgent(")
        assert report_pos < assistant_pos
        assert budget_pos < assistant_pos

    def test_no_skills_generates_no_toolset(self):
        project = DaedalusProject(name="finanzas")
        app = DaedalusApp(
            name="simple",
            agents=[Agent(name="a1", role=AgentRole.WORKER, model="deepseek-chat",
                          system_prompt="Simple.")],
            workflow=Workflow(entry_point="a1"),
        )
        files = _adk_files(app, project)
        agent_code = files["agent_simple/agent.py"]
        assert "SkillToolset" not in agent_code
        assert "SKILLS_DIR" not in agent_code

    def test_skill_state_key_injected_in_state_schema(self):
        project = DaedalusProject(name="finanzas")
        app = _make_skills_app()
        app.state = GraphState(fields=[StateField(name="resource_type", type=StateFieldType.STR)])
        app.workflow = Workflow(
            entry_point="assistant",
            edges=[Edge(from_agent="assistant", to_agent="budget_advisor")],
        )
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_assistant/agent.py"]

        assert "from pydantic.fields import FieldInfo" in agent_code
        assert (
            'FinanzasAssistantState.model_fields["_adk_activated_skill_assistant"]'
            " = FieldInfo(annotation=list | None)" in agent_code
        )
        assert "state_schema=FinanzasAssistantState," in agent_code

    def test_no_skill_state_key_without_skills(self):
        project = DaedalusProject(name="finanzas")
        app = _make_scatter_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_scatter/agent.py"]

        assert "FieldInfo" not in agent_code
        assert "_adk_activated_skill_" not in agent_code


def _make_routing_app() -> DaedalusApp:
    agents = [
        Agent(name="router", role=AgentRole.COORDINATOR, model="deepseek-chat",
              system_prompt="Determina el recurso."),
        Agent(name="assistant", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Asistente principal."),
        Agent(name="category_manager", role=AgentRole.WORKER, model="deepseek-chat",
              system_prompt="Especialista en categorías."),
    ]
    return DaedalusApp(
        name="finanzas-assistant",
        agents=agents,
        state=GraphState(fields=[StateField(name="resource_type", type=StateFieldType.STR)]),
        workflow=Workflow(
            entry_point="router",
            edges=[
                Edge(
                    from_agent="router", to_agent="category_manager",
                    type=EdgeType.CONDITIONAL,
                    condition=EdgeCondition(
                        field="resource_type",
                        operator=ConditionOperator.EQUALS,
                        value="categories",
                    ),
                ),
                Edge(from_agent="router", to_agent="assistant"),
            ],
        ),
    )


class TestWorkflowSingleTurn:
    def test_non_entry_workflow_nodes_use_single_turn(self):
        project = DaedalusProject(name="finanzas")
        app = _make_routing_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_assistant/agent.py"]

        assert agent_code.count('mode="single_turn",') == 2

        router_pos = agent_code.find("router = LlmAgent(")
        assistant_pos = agent_code.find("assistant = LlmAgent(")
        category_pos = agent_code.find("category_manager = LlmAgent(")
        assistant_mode = agent_code.find('mode="single_turn",', assistant_pos)
        category_mode = agent_code.find('mode="single_turn",', category_pos)
        assert 0 < assistant_mode < category_mode or 0 < category_mode < assistant_mode
        assert assistant_mode < agent_code.find("instruction=", assistant_pos)
        assert agent_code.find('mode="single_turn",', router_pos) > agent_code.find(
            "instruction=", router_pos
        )

    def test_sub_agents_not_marked_single_turn(self):
        project = DaedalusProject(name="finanzas")
        app = _make_skills_app()
        app.workflow = Workflow(
            entry_point="assistant",
            edges=[Edge(from_agent="assistant", to_agent="budget_advisor")],
        )
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_assistant/agent.py"]

        assert agent_code.count('mode="single_turn",') == 1
        report_pos = agent_code.find("report_generator = LlmAgent(")
        assert agent_code.find('mode="single_turn",', report_pos) == -1

    def test_route_dispatch_propagates_user_message(self):
        project = DaedalusProject(name="finanzas")
        app = _make_routing_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_assistant/agent.py"]

        assert "def _latest_user_message(ctx):" in agent_code
        assert "user_message = _latest_user_message(ctx)" in agent_code
        assert 'return Event(route="categories", output=user_message)' in agent_code
        assert 'return Event(route="default", output=user_message)' in agent_code

    def test_scatter_workers_and_aggregator_single_turn(self):
        project = DaedalusProject(name="finanzas")
        app = _make_scatter_app()
        files = _adk_files(app, project)
        agent_code = files["agent_finanzas_scatter/agent.py"]

        assert agent_code.count('mode="single_turn",') == 4
        coordinator_pos = agent_code.find("coordinator = LlmAgent(")
        coordinator_instruction = agent_code.find("instruction=", coordinator_pos)
        assert agent_code.find('mode="single_turn",', coordinator_pos) > coordinator_instruction


def _make_session_app(session: SessionConfig) -> DaedalusApp:
    return DaedalusApp(
        name="finanzas-agenttool",
        agents=[Agent(name="main", role=AgentRole.WORKER, model="deepseek-chat",
                      system_prompt="Asistente.")],
        workflow=Workflow(entry_point="main"),
        session=session,
    )


class TestGenerateSessionService:
    def test_in_memory_session_uri(self):
        project = DaedalusProject(name="finanzas")
        app = _make_session_app(SessionConfig(persistence=SessionPersistence.IN_MEMORY))
        files = _adk_files(app, project)
        server_code = files["server.py"]

        assert 'SESSION_SERVICE_URI = "memory://"' in server_code
        assert "session_service_uri=SESSION_SERVICE_URI," in server_code

    def test_sqlite_session_uri_default(self):
        project = DaedalusProject(name="finanzas")
        app = _make_session_app(SessionConfig(persistence=SessionPersistence.SQLITE))
        files = _adk_files(app, project)
        server_code = files["server.py"]

        assert 'SESSION_SERVICE_URI = "sqlite:///data/sessions.db"' in server_code

    def test_sqlite_session_uri_custom(self):
        project = DaedalusProject(name="finanzas")
        session = SessionConfig(
            persistence=SessionPersistence.SQLITE,
            database_url="sqlite:///mi_bd.db",
        )
        app = _make_session_app(session)
        files = _adk_files(app, project)
        assert 'SESSION_SERVICE_URI = "sqlite:///mi_bd.db"' in files["server.py"]

    def test_postgres_env_var_url(self):
        project = DaedalusProject(name="finanzas")
        session = SessionConfig(
            persistence=SessionPersistence.POSTGRESQL,
            database_url="$DATABASE_URL",
        )
        app = _make_session_app(session)
        files = _adk_files(app, project)
        server_code = files["server.py"]

        assert 'SESSION_SERVICE_URI = os.environ.get("DATABASE_URL")' in server_code
        assert 'SESSION_SERVICE_URI.startswith("postgresql://")' in server_code
        assert 'SESSION_SERVICE_URI = "postgresql+psycopg://"' in server_code

    def test_postgres_literal_url_normalized_to_psycopg(self):
        project = DaedalusProject(name="finanzas")
        session = SessionConfig(
            persistence=SessionPersistence.POSTGRESQL,
            database_url="postgresql://user:pass@localhost:5432/db",
        )
        app = _make_session_app(session)
        files = _adk_files(app, project)
        server_code = files["server.py"]

        assert (
            'SESSION_SERVICE_URI = "postgresql+psycopg://user:pass@localhost:5432/db"'
            in server_code
        )

    def test_postgres_url_with_driver_untouched(self):
        project = DaedalusProject(name="finanzas")
        session = SessionConfig(
            persistence=SessionPersistence.POSTGRESQL,
            database_url="postgresql+psycopg://user:pass@localhost:5432/db",
        )
        app = _make_session_app(session)
        files = _adk_files(app, project)

        assert (
            'SESSION_SERVICE_URI = "postgresql+psycopg://user:pass@localhost:5432/db"'
            in files["server.py"]
        )

    def test_sqlite_url_not_normalized(self):
        project = DaedalusProject(name="finanzas")
        session = SessionConfig(
            persistence=SessionPersistence.SQLITE,
            database_url="sqlite:///data/sessions.db",
        )
        app = _make_session_app(session)
        files = _adk_files(app, project)
        server_code = files["server.py"]

        assert "psycopg" not in server_code
        assert 'SESSION_SERVICE_URI = "sqlite:///data/sessions.db"' in server_code

    def test_cloud_sql_uses_database_url(self):
        project = DaedalusProject(name="finanzas")
        session = SessionConfig(
            persistence=SessionPersistence.CLOUD_SQL,
            database_url="$CLOUD_SQL_URL",
        )
        app = _make_session_app(session)
        files = _adk_files(app, project)
        assert 'os.environ.get("CLOUD_SQL_URL")' in files["server.py"]

    def test_unsupported_backend_emits_no_uri(self):
        project = DaedalusProject(name="finanzas")
        app = _make_session_app(SessionConfig(persistence=SessionPersistence.REDIS))
        files = _adk_files(app, project)
        server_code = files["server.py"]

        assert "SESSION_SERVICE_URI" not in server_code
        assert "session_service_uri=" not in server_code


class TestGenerateAppWrapper:
    def _agent_code(self, context=None):
        project = DaedalusProject(name="finanzas")
        app = _make_session_app(SessionConfig(persistence=SessionPersistence.IN_MEMORY))
        app.context = context
        files = _adk_files(app, project)
        return files["agent_finanzas_agenttool/agent.py"]

    def test_app_wrapper_without_context_config(self):
        agent_code = self._agent_code()

        assert "from google.adk.apps.app import App" in agent_code
        assert 'app = App(\n    name="agent_finanzas_agenttool",' in agent_code
        assert "root_agent=root_agent," in agent_code
        assert "EventsCompactionConfig" not in agent_code
        assert "ContextCacheConfig" not in agent_code

    def test_app_wrapper_with_compaction(self):
        agent_code = self._agent_code(ContextConfig(compress_enabled=True))

        assert "from google.adk.apps.app import App, EventsCompactionConfig" in agent_code
        assert "events_compaction_config=EventsCompactionConfig(" in agent_code
        assert "token_threshold=80000," in agent_code
        assert "event_retention_size=20," in agent_code
        assert "summarizer=LlmEventSummarizer(" in agent_code
        assert "llm=LiteLlm(model=\"deepseek-chat\")," in agent_code
        assert "from google.adk.apps.llm_event_summarizer import LlmEventSummarizer" in agent_code

    def test_app_wrapper_sliding_window_trigger(self):
        agent_code = self._agent_code(
            ContextConfig(
                compress_enabled=True,
                token_threshold=None,
                event_retention_size=None,
                compaction_interval=3,
                overlap_size=1,
            )
        )

        assert "compaction_interval=3," in agent_code
        assert "overlap_size=1," in agent_code
        assert "token_threshold=" not in agent_code

    def test_app_wrapper_without_summarizer(self):
        agent_code = self._agent_code(
            ContextConfig(compress_enabled=True, summarizer_enabled=False)
        )

        assert "LlmEventSummarizer" not in agent_code

    def test_app_wrapper_without_compaction_when_disabled(self):
        agent_code = self._agent_code(ContextConfig(compress_enabled=False, cache_enabled=False))

        assert "from google.adk.apps.app import App" in agent_code
        assert "EventsCompactionConfig" not in agent_code
        assert "ContextCacheConfig" not in agent_code

    def test_app_wrapper_with_cache_config(self):
        agent_code = self._agent_code(
            ContextConfig(compress_enabled=False, cache_enabled=True, cache_ttl_minutes=60)
        )

        assert "from google.adk.agents.context_cache_config import ContextCacheConfig" in agent_code
        assert "context_cache_config=ContextCacheConfig(" in agent_code
        assert "ttl_seconds=3600," in agent_code
