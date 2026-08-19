import pytest

from daedalus.schema.state import GraphState, StateField, StateFieldType, StateReducer


class TestStateField:
    def test_create_str_field(self):
        field = StateField(name="cooler_ref", type=StateFieldType.STR, reducer=StateReducer.OVERWRITE)
        assert field.name == "cooler_ref"
        assert field.type == StateFieldType.STR
        assert field.reducer == StateReducer.OVERWRITE
        assert field.default is None

    def test_create_with_default(self):
        field = StateField(
            name="max_retries",
            type=StateFieldType.INT,
            reducer=StateReducer.OVERWRITE,
            default=3,
        )
        assert field.default == 3

    def test_to_adk_type(self):
        assert StateField(name="x", type=StateFieldType.STR).to_adk_type() == "str"
        assert StateField(name="x", type=StateFieldType.INT).to_adk_type() == "int"
        assert StateField(name="x", type=StateFieldType.DICT).to_adk_type() == "dict"
        assert StateField(name="x", type=StateFieldType.LIST).to_adk_type() == "list"


class TestGraphState:
    def test_default_state(self):
        state = GraphState()
        assert state.messages_enabled is True
        assert state.fields == []

    def test_add_field(self):
        state = GraphState()
        field = StateField(name="cooler_ref", type=StateFieldType.STR, reducer=StateReducer.OVERWRITE)
        state.add_field(field)
        assert len(state.fields) == 1
        assert state.get_field("cooler_ref") is field

    def test_add_duplicate_field_raises(self):
        state = GraphState()
        state.add_field(StateField(name="x", type=StateFieldType.STR, reducer=StateReducer.OVERWRITE))
        with pytest.raises(ValueError, match="ya existe"):
            state.add_field(StateField(name="x", type=StateFieldType.INT, reducer=StateReducer.OVERWRITE))

    def test_get_nonexistent_field(self):
        state = GraphState()
        assert state.get_field("nonexistent") is None

    def test_append_reducer(self):
        state = GraphState()
        field = StateField(name="logs", type=StateFieldType.LIST, reducer=StateReducer.APPEND)
        state.add_field(field)
        assert state.get_field("logs").reducer == StateReducer.APPEND
