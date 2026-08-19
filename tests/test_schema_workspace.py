from daedalus.schema.workspace import DaedalusWorkspace


class TestDaedalusWorkspace:
    def test_default_workspace(self):
        ws = DaedalusWorkspace()
        assert ws.user == "default"
        assert ws.projects == []

    def test_add_project(self):
        ws = DaedalusWorkspace()
        ref = ws.add_project("test-proj", "/tmp/test")
        assert ref.name == "test-proj"
        assert "test-proj" in [p.name for p in ws.projects]

    def test_add_duplicate_raises(self):
        import pytest
        ws = DaedalusWorkspace()
        ws.add_project("test-proj", "/tmp/test")
        with pytest.raises(ValueError, match="ya existe"):
            ws.add_project("test-proj", "/tmp/other")

    def test_get_project(self):
        ws = DaedalusWorkspace()
        ws.add_project("test-proj", "/tmp/test")
        assert ws.get_project("test-proj") is not None
        assert ws.get_project("nonexistent") is None

    def test_remove_project(self):
        ws = DaedalusWorkspace()
        ws.add_project("test-proj", "/tmp/test")
        assert ws.remove_project("test-proj") is True
        assert ws.get_project("test-proj") is None
        assert ws.remove_project("nonexistent") is False

    def test_roundtrip(self):
        ws = DaedalusWorkspace(user="carlos")
        ws.add_project("proj1", "/tmp/proj1")
        ws.add_project("proj2", "/tmp/proj2")

        json_str = ws.model_dump_json(indent=2, by_alias=True)
        restored = DaedalusWorkspace.model_validate_json(json_str)

        assert restored.user == "carlos"
        assert len(restored.projects) == 2
        assert restored.get_project("proj1") is not None
        assert restored.get_project("proj2") is not None
