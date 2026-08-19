from daedalus.compiler.mcp_generator import (
    _build_url_expr,
    _format_function_args,
    _sanitize_arg,
    _to_snake_case,
    generate_mcp_server,
)
from daedalus.compiler.openapi_parser import EndpointInfo, ParameterInfo
from daedalus.schema.tools import MCPMode, ToolSet, ToolSource


class TestSnakeCase:
    def test_simple_operation_id(self):
        assert _to_snake_case("listCategories") == "list_categories"

    def test_with_underscores(self):
        assert _to_snake_case("get_user_by_id") == "get_user_by_id"

    def test_slashes_and_caps(self):
        result = _to_snake_case("coolTech_api_telemetryOs_list")
        assert "_" in result

    def test_empty(self):
        assert _to_snake_case("") == "unnamed_tool"


class TestSanitizeArg:
    def test_valid_name(self):
        assert _sanitize_arg("wallet_id") == "wallet_id"

    def test_starts_with_digit(self):
        assert _sanitize_arg("123abc") == "_123abc"

    def test_python_keyword(self):
        assert _sanitize_arg("from") == "from_"

    def test_special_chars(self):
        result = _sanitize_arg("user-name@domain")
        assert "@" not in result


class TestFormatFunctionArgs:
    def test_no_args(self):
        ep = EndpointInfo(method="get", path="/health", operation_id="healthCheck")
        assert _format_function_args(ep) == ""

    def test_path_param(self):
        ep = EndpointInfo(
            method="get",
            path="/users/{user_id}",
            operation_id="getUser",
            parameters=[ParameterInfo(name="user_id", location="path", required=True)],
        )
        args = _format_function_args(ep)
        assert "user_id: str" in args

    def test_query_param(self):
        ep = EndpointInfo(
            method="get",
            path="/users",
            operation_id="listUsers",
            parameters=[ParameterInfo(name="page", location="query", required=False)],
        )
        args = _format_function_args(ep)
        assert "page: str | None = None" in args

    def test_request_body(self):
        ep = EndpointInfo(
            method="post",
            path="/users",
            operation_id="createUser",
            has_request_body=True,
        )
        args = _format_function_args(ep)
        assert "body: dict" in args


class TestBuildUrlExpr:
    def test_no_params(self):
        expr = _build_url_expr("/categories")
        assert "{TARGET}" in expr
        assert "/categories" in expr

    def test_with_params(self):
        expr = _build_url_expr("/users/{user_id}/posts/{post_id}")
        assert "{TARGET}" in expr
        assert "{user_id}" in expr
        assert "{post_id}" in expr


class TestGenerateMcpServer:
    def test_generates_basic_server(self):
        ts = ToolSet(
            name="test_api",
            source=ToolSource.OPENAPI,
            source_path="./api.yaml",
            mode=MCPMode.DOCKER,
            target_api_url="$TEST_API_URL",
        )
        endpoints = [
            EndpointInfo(method="get", path="/health", operation_id="healthCheck", summary="Health check"),
        ]
        output = generate_mcp_server(ts, endpoints)
        content = output.server_py.content
        assert "from fastmcp import FastMCP" in content
        assert "import httpx" in content
        assert 'FastMCP("test_api")' in content
        assert 'os.getenv("TEST_API_URL"' in content
        assert "async def health_check" in content
        assert "Health check" in content
        assert "import asyncio" in content
        assert "asyncio.run(mcp.run_http_async(" in content
        assert 'transport="streamable-http"' in content
        assert 'allowed_origins=["*"]' in content

    def test_generates_requirements(self):
        ts = ToolSet(
            name="test_api",
            source=ToolSource.OPENAPI,
            source_path="./api.yaml",
            mode=MCPMode.DOCKER,
        )
        endpoints = [EndpointInfo(method="get", path="/health", operation_id="healthCheck")]
        output = generate_mcp_server(ts, endpoints)
        assert "fastmcp" in output.requirements_txt.content
        assert "httpx" in output.requirements_txt.content

    def test_multiple_endpoints(self):
        ts = ToolSet(
            name="test_api",
            source=ToolSource.OPENAPI,
            source_path="./api.yaml",
            mode=MCPMode.DOCKER,
        )
        endpoints = [
            EndpointInfo(method="get", path="/users", operation_id="listUsers"),
            EndpointInfo(method="post", path="/users", operation_id="createUser", has_request_body=True),
        ]
        output = generate_mcp_server(ts, endpoints)
        assert "@mcp.tool(" in output.server_py.content
        assert output.server_py.content.count("@mcp.tool(") == 2

    def test_target_url_without_env_var(self):
        ts = ToolSet(
            name="test_api",
            source=ToolSource.OPENAPI,
            source_path="./api.yaml",
            mode=MCPMode.DOCKER,
            target_api_url="https://api.example.com",
        )
        endpoints = [EndpointInfo(method="get", path="/health", operation_id="healthCheck")]
        output = generate_mcp_server(ts, endpoints)
        assert 'TARGET = os.getenv("TARGET_API_URL", "https://api.example.com")' in output.server_py.content
