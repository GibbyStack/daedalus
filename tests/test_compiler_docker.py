from daedalus.compiler.docker_generator import generate_docker_for_app, get_app_tool_sets
from daedalus.schema.app import DaedalusApp
from daedalus.schema.project import DaedalusProject
from daedalus.schema.session import SessionConfig, SessionPersistence
from daedalus.schema.tools import EndpointSelection, MCPMode, ToolSet, ToolSource


def _make_tool_set(name: str, port: int | None = None, api_url: str | None = None) -> ToolSet:
    return ToolSet(
        name=name,
        source=ToolSource.OPENAPI,
        source_path=f"./{name}.yaml",
        mode=MCPMode.DOCKER,
        docker_port=port,
        target_api_url=api_url,
        endpoints=[EndpointSelection(method="get", path="/health", operation_id="healthCheck")],
    )


def _make_project(tool_sets: list[ToolSet] | None = None) -> DaedalusProject:
    return DaedalusProject(
        name="test_project",
        tool_sets=tool_sets or [],
    )


class TestGetAppToolSets:
    def test_filters_openapi_only(self):
        mcp_ts = ToolSet(
            name="agent_tool",
            source=ToolSource.MCP,
            source_agent="my_agent",
        )
        project = _make_project([_make_tool_set("api"), mcp_ts])
        result = get_app_tool_sets(project, {"api", "agent_tool"})
        assert len(result) == 1
        assert result[0].name == "api"

    def test_filters_no_endpoints(self):
        ts = ToolSet(
            name="empty_api",
            source=ToolSource.OPENAPI,
            source_path="./empty.yaml",
            mode=MCPMode.DOCKER,
        )
        project = _make_project([ts, _make_tool_set("valid_api")])
        result = get_app_tool_sets(project, {"empty_api", "valid_api"})
        assert len(result) == 1
        assert result[0].name == "valid_api"

    def test_only_matching_names(self):
        ts1 = _make_tool_set("api1")
        ts2 = _make_tool_set("api2")
        project = _make_project([ts1, ts2])
        result = get_app_tool_sets(project, {"api1"})
        assert len(result) == 1
        assert result[0].name == "api1"


class TestGenerateDockerForApp:
    def test_generates_dockerfiles(self):
        ts = _make_tool_set("cooler_mcp", port=8080)
        project = _make_project([ts])
        output = generate_docker_for_app(project, {"cooler_mcp"})
        assert output is not None
        assert len(output.dockerfiles) == 1
        df = output.dockerfiles[0]
        assert "cooler_mcp" in df.path
        assert "FROM python:3.11-slim" in df.content
        assert "EXPOSE 8080" in df.content
        assert "fastmcp" in df.content

    def test_generates_compose(self):
        ts = _make_tool_set("cooler_mcp", port=8080)
        project = _make_project([ts])
        output = generate_docker_for_app(project, {"cooler_mcp"})
        assert output is not None
        assert "docker-compose.mcp.yaml" in output.compose.path
        assert "cooler_mcp:" in output.compose.content
        assert "8080:8080" in output.compose.content
        assert "daedalus-mcp" in output.compose.content

    def test_compose_includes_env_vars(self):
        project = DaedalusProject(
            name="test_project",
            tool_sets=[_make_tool_set("api", port=8080, api_url="$MY_API_URL")],
        )
        output = generate_docker_for_app(project, {"api"})
        assert output is not None
        assert "MY_API_URL" in output.compose.content

    def test_no_tool_sets_returns_none(self):
        project = _make_project([])
        output = generate_docker_for_app(project, set())
        assert output is None


class TestDockerfileTemplate:
    def test_dockerfile_has_required_parts(self):
        ts = _make_tool_set("test_mcp", port=9090)
        project = _make_project([ts])
        output = generate_docker_for_app(project, {"test_mcp"})
        assert output is not None
        df = output.dockerfiles[0].content
        assert "FROM python:3.11-slim" in df
        assert "WORKDIR /app" in df
        assert "pip install" in df
        assert "server.py" in df
        assert "EXPOSE 9090" in df


class TestUnifiedComposeSession:
    def _compose_content(self, session: SessionConfig, tmp_path) -> str:
        from daedalus.cli.commands.build import _build_unified_compose

        app = DaedalusApp(name="test-app", session=session)
        _build_unified_compose(tmp_path, [], _make_project([]), "test-app", app)
        return (tmp_path / "docker-compose.yaml").read_text()

    def test_sqlite_mounts_data_volume(self, tmp_path):
        content = self._compose_content(
            SessionConfig(persistence=SessionPersistence.SQLITE), tmp_path
        )
        assert "volumes:" in content
        assert "- ./data:/app/data" in content

    def test_in_memory_no_volume(self, tmp_path):
        content = self._compose_content(
            SessionConfig(persistence=SessionPersistence.IN_MEMORY), tmp_path
        )
        assert "volumes:" not in content
        assert "./data:/app/data" not in content

    def test_postgresql_no_volume(self, tmp_path):
        content = self._compose_content(
            SessionConfig(
                persistence=SessionPersistence.POSTGRESQL,
                database_url="$DATABASE_URL",
            ),
            tmp_path,
        )
        assert "volumes:" not in content
        assert "./data:/app/data" not in content


class TestBuildRequirements:
    def _requirements(self, session: SessionConfig) -> str:
        from daedalus.cli.commands.build import _build_requirements

        return _build_requirements(DaedalusApp(name="test-app", session=session))

    def test_base_requirements(self):
        content = self._requirements(SessionConfig(persistence=SessionPersistence.IN_MEMORY))
        assert "google-adk==2.6.2" in content
        assert "google-adk[mcp]" in content
        assert "sqlalchemy" not in content
        assert "psycopg" not in content

    def test_sqlite_requirements_no_sqlalchemy(self):
        content = self._requirements(SessionConfig(persistence=SessionPersistence.SQLITE))
        assert "sqlalchemy" not in content

    def test_postgresql_requirements_include_db_deps(self):
        content = self._requirements(
            SessionConfig(
                persistence=SessionPersistence.POSTGRESQL,
                database_url="$DATABASE_URL",
            )
        )
        assert "sqlalchemy>=2,<3" in content
        assert "psycopg[binary]>=3" in content

    def test_cloud_sql_requirements_include_db_deps(self):
        content = self._requirements(
            SessionConfig(
                persistence=SessionPersistence.CLOUD_SQL,
                database_url="$CLOUD_SQL_URL",
            )
        )
        assert "sqlalchemy>=2,<3" in content
        assert "psycopg[binary]>=3" in content
        assert "./data:/app/data" not in content
