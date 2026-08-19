import tempfile
from pathlib import Path

import pytest

from daedalus.schema.app import DaedalusApp
from daedalus.schema.project import DaedalusProject
from daedalus.schema.workspace import DaedalusWorkspace
from daedalus.serialization import (
    StateLoadError,
    export_json_schema,
    init_app,
    init_project,
    load_app,
    load_apps_for_project,
    load_project,
    load_project_and_app,
    load_workspace,
    save_app,
    save_project,
    save_workspace,
    validate_app,
    validate_project,
    validate_project_file,
    validate_workspace,
)


class TestWorkspaceIO:
    def test_save_and_load(self):
        ws = DaedalusWorkspace(user="carlos")
        ws.add_project("test", "/tmp/test")
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            path = Path(f.name)
        try:
            save_workspace(ws, path)
            loaded = load_workspace(path)
            assert loaded.user == "carlos"
            assert loaded.get_project("test") is not None
        finally:
            path.unlink(missing_ok=True)


class TestProjectIO:
    def test_save_and_load(self):
        project = DaedalusProject(name="test-proj", apps=["app1", "app2"])
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            path = Path(f.name)
        try:
            save_project(project, path)
            loaded = load_project(path)
            assert loaded.name == "test-proj"
            assert loaded.apps == ["app1", "app2"]
        finally:
            path.unlink(missing_ok=True)


class TestAppIO:
    def test_save_and_load(self):
        app = DaedalusApp(name="test-app", description="test")
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            path = Path(f.name)
        try:
            save_app(app, path)
            loaded = load_app(path)
            assert loaded.name == "test-app"
            assert loaded.description == "test"
        finally:
            path.unlink(missing_ok=True)


class TestInit:
    def test_init_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, directory = init_project("my-project", tmp)
            assert project.name == "my-project"
            assert (directory / ".daedalus" / "project.json").exists()
            assert (directory / ".daedalus" / "apps").is_dir()
            assert (directory / "build").is_dir()

            result = validate_project_file(directory / ".daedalus" / "project.json")
            assert result.is_valid

    def test_init_app(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, directory = init_project("my-project", tmp)
            app, updated_project = init_app(project, directory, "my-app")
            assert app.name == "my-app"
            assert "my-app" in updated_project.apps
            assert (directory / ".daedalus" / "apps" / "my-app.json").exists()

    def test_init_duplicate_app_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, directory = init_project("my-project", tmp)
            init_app(project, directory, "my-app")
            with pytest.raises(StateLoadError, match="ya existe"):
                init_app(project, directory, "my-app")


class TestLoadProjectAndApp:
    def test_loads_both(self):
        fixtures = Path(__file__).parent / "fixtures" / "solkos"
        project, app = load_project_and_app(fixtures, "task-flow")
        assert project.name == "solkos"
        assert app.name == "task-flow"

    def test_raises_on_unknown_app(self):
        fixtures = Path(__file__).parent / "fixtures" / "solkos"
        with pytest.raises(StateLoadError, match="no encontrada"):
            load_project_and_app(fixtures, "nonexistent")

    def test_load_all_apps(self):
        fixtures = Path(__file__).parent / "fixtures" / "solkos"
        apps = load_apps_for_project(fixtures)
        assert len(apps) == 3
        assert all(isinstance(a, DaedalusApp) for a in apps.values())


class TestValidation:
    def test_validate_workspace_valid(self):
        ws = DaedalusWorkspace(user="test")
        result = validate_workspace(ws.model_dump())
        assert result.is_valid

    def test_validate_workspace_invalid(self):
        result = validate_workspace({"user": 123})
        assert not result.is_valid

    def test_validate_project_valid(self):
        project = DaedalusProject(name="test")
        result = validate_project(project.model_dump())
        assert result.is_valid

    def test_validate_project_invalid(self):
        result = validate_project({"name": 123, "apps": "not_a_list"})
        assert not result.is_valid

    def test_validate_app_valid(self):
        app = DaedalusApp(name="test")
        result = validate_app(app.model_dump())
        assert result.is_valid

    def test_validate_app_invalid(self):
        result = validate_app({"agents": "not_a_list"})
        assert not result.is_valid


class TestExportSchema:
    def test_workspace_schema(self):
        schema = export_json_schema("workspace")
        assert schema["type"] == "object"
        assert "projects" in schema["properties"]

    def test_project_schema(self):
        schema = export_json_schema("project")
        assert schema["type"] == "object"
        assert "apps" in schema["properties"]
        assert "model_presets" in schema["properties"]

    def test_app_schema(self):
        schema = export_json_schema("app")
        assert schema["type"] == "object"
        assert "agents" in schema["properties"]
        assert "workflow" in schema["properties"]

    def test_invalid_model_name(self):
        with pytest.raises(ValueError, match="Modelo desconocido"):
            export_json_schema("invalid")
