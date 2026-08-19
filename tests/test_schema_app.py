from daedalus.schema.agent import Agent, AgentRole
from daedalus.schema.app import DaedalusApp
from daedalus.schema.context import ContextConfig
from daedalus.schema.session import SessionConfig, SessionPersistence
from daedalus.schema.state import GraphState, StateField, StateFieldType, StateReducer
from daedalus.schema.workflow import ConditionOperator, Edge, EdgeCondition, EdgeType, Workflow


class TestDaedalusApp:
    def test_minimal_app(self):
        app = DaedalusApp(name="test-app")
        assert app.name == "test-app"
        assert app.target == "google-adk"
        assert app.agents == []
        assert app.workflow.entry_point is None
        assert app.session.persistence == SessionPersistence.IN_MEMORY
        assert app.context is None

    def test_context_opt_in(self):
        app = DaedalusApp(
            name="test",
            context=ContextConfig(compress_enabled=True, cache_enabled=True, cache_ttl_minutes=30),
        )
        assert app.context is not None
        assert app.context.compress_enabled is True
        assert app.context.cache_enabled is True
        assert app.context.cache_ttl_minutes == 30

    def test_context_roundtrip(self):
        app = DaedalusApp(
            name="test",
            context=ContextConfig(
                compress_enabled=False,
                token_threshold=40000,
                compaction_interval=3,
                overlap_size=1,
            ),
        )
        restored = DaedalusApp.model_validate_json(app.model_dump_json())
        assert restored.context is not None
        assert restored.context.compress_enabled is False
        assert restored.context.token_threshold == 40000
        assert restored.context.compaction_interval == 3
        assert restored.context.overlap_size == 1

    def test_session_default(self):
        app = DaedalusApp(name="test")
        assert app.session.persistence == SessionPersistence.IN_MEMORY
        assert app.session.database_url is None

    def test_session_custom(self):
        app = DaedalusApp(
            name="test",
            session=SessionConfig(
                persistence=SessionPersistence.POSTGRESQL,
                database_url="postgres://localhost/test",
                table_name="my_sessions",
            ),
        )
        assert app.session.persistence == SessionPersistence.POSTGRESQL
        assert app.session.database_url == "postgres://localhost/test"
        assert app.session.table_name == "my_sessions"

    def test_full_app_roundtrip(self):
        app = DaedalusApp(
            name="full-app",
            description="App completa de prueba",
            state=GraphState(
                messages_enabled=True,
                fields=[
                    StateField(name="cooler_ref", type=StateFieldType.STR, reducer=StateReducer.OVERWRITE),
                ],
            ),
            agents=[
                Agent(name="router", role=AgentRole.COORDINATOR, model="gemini-1.5-flash",
                      system_prompt="Eres un router."),
                Agent(name="worker", role=AgentRole.WORKER, model="gemini-1.5-pro",
                      system_prompt="Eres un worker.", tools=["test_mcp"]),
            ],
            workflow=Workflow(
                entry_point="router",
                edges=[
                    Edge(from_agent="router", to_agent="worker", type=EdgeType.CONDITIONAL,
                         condition=EdgeCondition(field="cooler_ref", operator=ConditionOperator.IS_NOT_NULL)),
                ],
            ),
        )

        json_str = app.model_dump_json(indent=2, by_alias=True)
        restored = DaedalusApp.model_validate_json(json_str)

        assert restored.name == "full-app"
        assert restored.description == "App completa de prueba"
        assert len(restored.agents) == 2
        assert restored.workflow.entry_point == "router"
        assert len(restored.workflow.edges) == 1
        assert restored.workflow.edges[0].from_agent == "router"
        assert restored.workflow.edges[0].to_agent == "worker"

    def test_get_agent(self):
        app = DaedalusApp(
            name="test",
            agents=[
                Agent(name="agent1", role=AgentRole.WORKER, system_prompt="test"),
                Agent(name="agent2", role=AgentRole.COORDINATOR, system_prompt="test"),
            ],
        )
        assert app.get_agent("agent1").role == AgentRole.WORKER
        assert app.get_agent("agent2").role == AgentRole.COORDINATOR
        assert app.get_agent("nonexistent") is None
