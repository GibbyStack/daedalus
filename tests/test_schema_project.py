from daedalus.schema.memory import Memory, MemoryType
from daedalus.schema.model import ModelPreset, ModelProvider
from daedalus.schema.project import DaedalusProject
from daedalus.schema.tools import ToolSet, ToolSource


class TestDaedalusProject:
    def test_minimal_project(self):
        project = DaedalusProject(name="test-project")
        assert project.name == "test-project"
        assert project.version == "0.1.0"
        assert project.apps == []

    def test_add_app(self):
        project = DaedalusProject(name="test")
        project.add_app("my-app")
        assert "my-app" in project.apps

    def test_add_duplicate_app_raises(self):
        import pytest
        project = DaedalusProject(name="test")
        project.add_app("my-app")
        with pytest.raises(ValueError, match="ya existe"):
            project.add_app("my-app")

    def test_remove_app(self):
        project = DaedalusProject(name="test", apps=["app1", "app2"])
        assert project.remove_app("app1") is True
        assert "app1" not in project.apps
        assert project.remove_app("nonexistent") is False

    def test_shared_resources_roundtrip(self):
        project = DaedalusProject(
            name="shared-test",
            apps=["app1"],
            model_presets=[
                ModelPreset(
                    name="fast", provider=ModelProvider.GEMINI, model="gemini-1.5-flash",
                    temperature=0.2, max_output_tokens=1024,
                ),
            ],
            tool_sets=[
                ToolSet(name="my_tools", source=ToolSource.OPENAPI, source_path="./api.yaml"),
            ],
            memories=[
                Memory(name="my_memory", type=MemoryType.LONG_TERM, vector_db="pgvector", connection_url="$PG_URI"),
            ],
        )

        json_str = project.model_dump_json(indent=2, by_alias=True)
        restored = DaedalusProject.model_validate_json(json_str)

        assert restored.name == "shared-test"
        assert restored.apps == ["app1"]
        assert restored.get_model_preset("fast").model == "gemini-1.5-flash"
        assert restored.get_tool_set("my_tools").source == "openapi"
        assert restored.get_memory("my_memory").vector_db == "pgvector"
