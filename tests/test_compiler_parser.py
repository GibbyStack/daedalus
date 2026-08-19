from pathlib import Path

from daedalus.compiler.openapi_parser import EndpointInfo, parse_openapi_file


class TestParseOAS3:
    def test_parses_hermes_json(self):
        path = Path("/Users/carlos/Desktop/hermes.json")
        if not path.exists():
            return
        endpoints = parse_openapi_file(str(path))
        assert len(endpoints) == 50
        assert all(isinstance(ep, EndpointInfo) for ep in endpoints)

        first = endpoints[0]
        assert first.method == "get"
        assert first.path == "/categories"
        assert first.operation_id == "list_categories_categories_get"
        assert first.summary == "List Categories"

    def test_parses_query_params(self):
        path = Path("/Users/carlos/Desktop/hermes.json")
        if not path.exists():
            return
        endpoints = parse_openapi_file(str(path))
        first = endpoints[0]
        query_params = [p for p in first.parameters if p.location == "query"]
        assert any(p.name == "type" for p in query_params)

    def test_parses_path_params(self):
        path = Path("/Users/carlos/Desktop/hermes.json")
        if not path.exists():
            return
        endpoints = parse_openapi_file(str(path))
        get_one = [e for e in endpoints if e.operation_id == "get_category_categories__category_id__get"][0]
        path_params = [p for p in get_one.parameters if p.location == "path"]
        assert any(p.name == "category_id" for p in path_params)

    def test_detects_request_body(self):
        path = Path("/Users/carlos/Desktop/hermes.json")
        if not path.exists():
            return
        endpoints = parse_openapi_file(str(path))
        create = [e for e in endpoints if e.operation_id == "create_category_categories_post"][0]
        assert create.has_request_body


class TestParseSwagger2:
    def test_parses_coolview_json(self):
        path = Path("/Users/carlos/Desktop/coolview.json")
        if not path.exists():
            return
        endpoints = parse_openapi_file(str(path))
        assert len(endpoints) == 8
        assert all(isinstance(ep, EndpointInfo) for ep in endpoints)

        auth = [e for e in endpoints if e.operation_id == "api_token_create"][0]
        assert auth.method == "post"
        assert auth.has_request_body

    def test_parses_swagger_query_params(self):
        path = Path("/Users/carlos/Desktop/coolview.json")
        if not path.exists():
            return
        endpoints = parse_openapi_file(str(path))
        telemetry = [e for e in endpoints if e.operation_id == "coolTech_api_telemetryOs_list"][0]
        query_params = [p for p in telemetry.parameters if p.location == "query"]
        assert len(query_params) >= 3


class TestEndpointInfo:
    def test_display_label(self):
        ep = EndpointInfo(
            method="get",
            path="/users/{id}",
            operation_id="getUser",
            summary="Get user by ID",
        )
        label = ep.display_label
        assert "GET" in label
        assert "/users/{id}" in label
        assert "getUser" in label
        assert "Get user by ID" in label

    def test_display_label_no_summary(self):
        ep = EndpointInfo(method="post", path="/users", operation_id="createUser")
        label = ep.display_label
        assert "POST" in label
        assert "/users" in label
        assert "createUser" in label
        assert label.endswith("createUser)")

    def test_default_selected(self):
        ep = EndpointInfo(method="get", path="/health")
        assert ep.selected is True
