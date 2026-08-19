import pytest

from daedalus.schema.workflow import (
    ConditionOperator,
    Edge,
    EdgeCondition,
    EdgeType,
    Interrupt,
    InterruptType,
    Workflow,
)


class TestEdge:
    def test_direct_edge(self):
        edge = Edge(from_agent="A", to_agent="B")
        assert edge.from_agent == "A"
        assert edge.to_agent == "B"
        assert edge.type == EdgeType.DIRECT
        assert edge.condition is None

    def test_conditional_edge(self):
        edge = Edge(
            from_agent="A",
            to_agent="B",
            type=EdgeType.CONDITIONAL,
            condition=EdgeCondition(
                field="cooler_ref",
                operator=ConditionOperator.IS_NOT_NULL,
            ),
        )
        assert edge.type == EdgeType.CONDITIONAL
        assert edge.condition.field == "cooler_ref"
        assert edge.condition.operator == ConditionOperator.IS_NOT_NULL

    def test_conditional_with_value(self):
        edge = Edge(
            from_agent="A",
            to_agent="B",
            type=EdgeType.CONDITIONAL,
            condition=EdgeCondition(
                field="proposed_action",
                operator=ConditionOperator.EQUALS,
                value="REBOOT",
            ),
        )
        assert edge.condition.value == "REBOOT"

    def test_edge_serialization(self):
        edge = Edge(from_agent="A", to_agent="B")
        data = edge.model_dump(by_alias=True)
        assert data["from"] == "A"
        assert data["to"] == "B"


class TestWorkflow:
    def test_empty_workflow(self):
        wf = Workflow()
        assert wf.entry_point is None
        assert wf.edges == []
        assert wf.interrupts == []

    def test_with_entry_and_edges(self):
        wf = Workflow(
            entry_point="triage_router",
            edges=[
                Edge(from_agent="triage_router", to_agent="task_specialist", type=EdgeType.CONDITIONAL,
                     condition=EdgeCondition(field="cooler_ref", operator=ConditionOperator.IS_NOT_NULL)),
            ],
        )
        assert wf.entry_point == "triage_router"
        assert len(wf.edges) == 1

    def test_with_interrupts(self):
        wf = Workflow(
            interrupts=[
                Interrupt(agent_name="diag_operator", interrupt_type=InterruptType.BEFORE_NODE),
            ],
        )
        assert len(wf.interrupts) == 1
        assert wf.interrupts[0].interrupt_type == InterruptType.BEFORE_NODE

    def test_max_iterations_default(self):
        wf = Workflow()
        assert wf.max_iterations == 10

    def test_max_iterations_custom(self):
        wf = Workflow(max_iterations=5)
        assert wf.max_iterations == 5

    def test_max_iterations_min_one(self):
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            Workflow(max_iterations=0)
