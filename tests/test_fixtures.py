from pathlib import Path

from daedalus.schema.agent import AgentRole
from daedalus.schema.session import SessionPersistence
from daedalus.serialization import (
    load_app,
    load_apps_for_project,
    load_project,
    load_project_and_app,
    load_workspace,
    validate_app_file,
    validate_project_file,
    validate_workspace_file,
)

FIXTURES = Path(__file__).parent / "fixtures"
SOLKOS = FIXTURES / "solkos"
DAEDALUS_DIR = SOLKOS / ".daedalus"


class TestWorkspace:
    def test_loads_and_validates(self):
        result = validate_workspace_file(FIXTURES / "workspace.json")
        assert result.is_valid, f"Errors: {result.errors}"

    def test_has_solkos_project(self):
        ws = load_workspace(FIXTURES / "workspace.json")
        assert ws.user == "carlos"
        solkos = ws.get_project("solkos")
        assert solkos is not None
        assert "solkos" in solkos.path


class TestProject:
    def test_loads_and_validates(self):
        result = validate_project_file(DAEDALUS_DIR / "project.json")
        assert result.is_valid, f"Errors: {result.errors}"

    def test_shared_resources(self):
        project = load_project(DAEDALUS_DIR / "project.json")
        assert project.name == "solkos"
        assert len(project.apps) == 3
        assert "task-flow" in project.apps
        assert "diag-flow" in project.apps
        assert "audit-flow" in project.apps

    def test_model_presets(self):
        project = load_project(DAEDALUS_DIR / "project.json")
        fast = project.get_model_preset("fast")
        assert fast is not None
        assert fast.model == "gemini-1.5-flash"
        pro = project.get_model_preset("pro")
        assert pro.model == "gemini-1.5-pro"

    def test_tool_sets(self):
        project = load_project(DAEDALUS_DIR / "project.json")
        cooler = project.get_tool_set("cooler_mcp")
        assert cooler is not None
        assert len(cooler.endpoints) == 2
        iot = project.get_tool_set("iot_mcp")
        assert iot is not None

    def test_memories(self):
        project = load_project(DAEDALUS_DIR / "project.json")
        memory = project.get_memory("manuales_tecnicos")
        assert memory is not None
        assert memory.type == "long_term"
        assert memory.vector_db == "pgvector"

    def test_agent_tool(self):
        project = load_project(DAEDALUS_DIR / "project.json")
        agent_tool = project.get_tool_set("run_telemetry_audit")
        assert agent_tool is not None
        assert agent_tool.source_agent == "telemetry_analyst"
        assert agent_tool.tool_description is not None


class TestScene1:
    def test_loads_and_validates(self):
        result = validate_app_file(DAEDALUS_DIR / "apps" / "task-flow.json")
        assert result.is_valid, f"Errors: {result.errors}"

    def test_load_with_project(self):
        project, app = load_project_and_app(SOLKOS, "task-flow")
        assert project.name == "solkos"
        assert app.name == "task-flow"

    def test_agent_roles(self):
        app = load_app(DAEDALUS_DIR / "apps" / "task-flow.json")
        triage = app.get_agent("triage_router")
        specialist = app.get_agent("task_specialist")
        assert triage.role == AgentRole.COORDINATOR
        assert specialist.role == AgentRole.WORKER
        assert "cooler_mcp" in specialist.tools

    def test_edge_is_conditional(self):
        app = load_app(DAEDALUS_DIR / "apps" / "task-flow.json")
        edge = app.workflow.edges[0]
        assert edge.type == "conditional"
        assert edge.condition.field == "cooler_ref"

    def test_session_is_in_memory(self):
        app = load_app(DAEDALUS_DIR / "apps" / "task-flow.json")
        assert app.session.persistence == SessionPersistence.IN_MEMORY


class TestScene2:
    def test_loads_and_validates(self):
        result = validate_app_file(DAEDALUS_DIR / "apps" / "diag-flow.json")
        assert result.is_valid, f"Errors: {result.errors}"

    def test_has_hitl_interrupt(self):
        app = load_app(DAEDALUS_DIR / "apps" / "diag-flow.json")
        assert len(app.workflow.interrupts) == 1
        assert app.workflow.interrupts[0].agent_name == "diag_operator"

    def test_investigator_has_memory_attached(self):
        app = load_app(DAEDALUS_DIR / "apps" / "diag-flow.json")
        investigator = app.get_agent("diag_investigator")
        assert "manuales_tecnicos" in investigator.memories

    def test_session_is_postgresql(self):
        app = load_app(DAEDALUS_DIR / "apps" / "diag-flow.json")
        assert app.session.persistence == SessionPersistence.POSTGRESQL
        assert app.session.database_url == "$DATABASE_URL"
        assert app.session.table_name == "diag_sessions"


class TestScene3:
    def test_loads_and_validates(self):
        result = validate_app_file(DAEDALUS_DIR / "apps" / "audit-flow.json")
        assert result.is_valid, f"Errors: {result.errors}"

    def test_manager_has_sub_agent(self):
        app = load_app(DAEDALUS_DIR / "apps" / "audit-flow.json")
        manager = app.get_agent("support_manager")
        assert "telemetry_analyst" in manager.sub_agents


class TestIntegration:
    def test_load_all_apps(self):
        apps = load_apps_for_project(SOLKOS)
        assert len(apps) == 3
        assert "task-flow" in apps
        assert "diag-flow" in apps
        assert "audit-flow" in apps

    def test_project_has_all_app_names(self):
        project = load_project(DAEDALUS_DIR / "project.json")
        apps = load_apps_for_project(SOLKOS)
        assert set(project.apps) == set(apps.keys())
