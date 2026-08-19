import pytest
from pydantic import ValidationError

from daedalus.schema.agent import Agent, AgentRole


class TestAgent:
    def test_create_worker(self):
        agent = Agent(
            name="task_specialist",
            role=AgentRole.WORKER,
            model="gemini-1.5-pro",
            system_prompt="Eres un especialista en tareas.",
        )
        assert agent.name == "task_specialist"
        assert agent.role == AgentRole.WORKER
        assert agent.model == "gemini-1.5-pro"

    def test_create_coordinator(self):
        agent = Agent(
            name="triage_router",
            role=AgentRole.COORDINATOR,
            system_prompt="Eres un router de intenciones.",
        )
        assert agent.role == AgentRole.COORDINATOR
        assert agent.model == "gemini-1.5-flash"

    def test_default_values(self):
        agent = Agent(name="test", role=AgentRole.WORKER, system_prompt="test")
        assert agent.model == "gemini-1.5-flash"
        assert agent.tools == []
        assert agent.memories == []
        assert agent.sub_agents == []
        assert agent.description is None
        assert agent.model_preset is None

    def test_with_tools_and_memories(self):
        agent = Agent(
            name="diag_operator",
            role=AgentRole.WORKER,
            system_prompt="test",
            tools=["iot_mcp"],
            memories=["manuales_tecnicos"],
        )
        assert agent.tools == ["iot_mcp"]
        assert agent.memories == ["manuales_tecnicos"]

    def test_with_sub_agents(self):
        agent = Agent(
            name="support_manager",
            role=AgentRole.COORDINATOR,
            system_prompt="test",
            sub_agents=["telemetry_analyst"],
        )
        assert agent.sub_agents == ["telemetry_analyst"]

    def test_with_agent_tools(self):
        agent = Agent(
            name="support_manager",
            role=AgentRole.COORDINATOR,
            system_prompt="test",
            agent_tools=["report_generator"],
        )
        assert agent.agent_tools == ["report_generator"]
        assert agent.add_agent_tool("report_generator") is False
        assert agent.add_agent_tool("auditor") is True
        assert agent.remove_agent_tool("auditor") is True
        assert agent.remove_agent_tool("auditor") is False

    def test_name_is_required(self):
        with pytest.raises(ValidationError):
            Agent(role=AgentRole.WORKER, system_prompt="test")

    def test_system_prompt_is_required(self):
        with pytest.raises(ValidationError):
            Agent(name="test", role=AgentRole.WORKER)
