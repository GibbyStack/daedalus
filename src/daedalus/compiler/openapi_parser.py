from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class ParameterInfo:
    name: str
    location: str  # path, query, header
    required: bool = False
    schema_type: str | None = None
    description: str | None = None


@dataclass
class EndpointInfo:
    method: str
    path: str
    operation_id: str | None = None
    summary: str | None = None
    description: str | None = None
    tags: list[str] = field(default_factory=list)
    parameters: list[ParameterInfo] = field(default_factory=list)
    has_request_body: bool = False
    request_body_schema: dict | None = None
    body_properties: list[dict] = field(default_factory=list)
    selected: bool = True

    @property
    def display_label(self) -> str:
        method_padded = self.method.upper().ljust(7)
        op_id = f" ({self.operation_id})" if self.operation_id else ""
        summary = f" - {self.summary}" if self.summary else ""
        return f"{method_padded} {self.path}{op_id}{summary}"


def parse_openapi_file(filepath: str | Path) -> list[EndpointInfo]:
    path = Path(filepath)
    raw = path.read_text(encoding="utf-8")

    if path.suffix in (".yaml", ".yml"):
        spec = yaml.safe_load(raw)
    else:
        spec = json.loads(raw)

    if "openapi" in spec:
        return _parse_oas3(spec)
    elif "swagger" in spec:
        return _parse_swagger2(spec)
    else:
        raise ValueError(f"No se reconoce como OpenAPI: {filepath}")


def _parse_oas3(spec: dict) -> list[EndpointInfo]:
    endpoints: list[EndpointInfo] = []
    paths: dict = spec.get("paths", {})

    for path_url, path_item in paths.items():
        for method in ("get", "post", "put", "delete", "patch", "options", "head"):
            operation = path_item.get(method)
            if not operation:
                continue

            op_id = operation.get("operationId")
            summary = operation.get("summary")
            description = operation.get("description")
            tags = operation.get("tags", [])

            parameters: list[ParameterInfo] = []
            for param_spec in operation.get("parameters", []):
                param_schema = param_spec.get("schema", {})
                parameters.append(ParameterInfo(
                    name=param_spec["name"],
                    location=param_spec["in"],
                    required=param_spec.get("required", False),
                    schema_type=_extract_type(param_schema),
                    description=param_spec.get("description"),
                ))

            request_body = operation.get("requestBody")
            has_body = request_body is not None
            body_schema = None
            body_properties: list[dict] = []
            if has_body:
                if isinstance(request_body, dict) and "$ref" in request_body:
                    request_body = _resolve_schema_ref(request_body, spec)
                content = request_body.get("content", {})
                json_content = content.get("application/json", content.get("*/*", {}))
                body_schema = json_content.get("schema")
                body_properties = _extract_body_properties(body_schema, spec)

            endpoints.append(EndpointInfo(
                method=method,
                path=path_url,
                operation_id=op_id,
                summary=summary,
                description=description,
                tags=tags,
                parameters=parameters,
                has_request_body=has_body,
                request_body_schema=body_schema,
                body_properties=body_properties,
            ))

    return endpoints


def _parse_swagger2(spec: dict) -> list[EndpointInfo]:
    endpoints: list[EndpointInfo] = []
    paths: dict = spec.get("paths", {})

    for path_url, path_item in paths.items():
        path_params: list[ParameterInfo] = []
        for param in path_item.get("parameters", []):
            path_params.append(ParameterInfo(
                name=param["name"],
                location=param["in"],
                required=param.get("required", False),
                schema_type=param.get("type"),
                description=param.get("description"),
            ))

        for method in ("get", "post", "put", "delete", "patch", "options", "head"):
            operation = path_item.get(method)
            if not operation:
                continue

            op_id = operation.get("operationId")
            summary = operation.get("summary")
            description = operation.get("description")
            tags = operation.get("tags", [])

            parameters: list[ParameterInfo] = []
            has_body = False
            body_schema = None

            for param_spec in operation.get("parameters", []):
                p_in = param_spec.get("in")
                if p_in == "body":
                    has_body = True
                    body_schema = param_spec.get("schema")
                else:
                    parameters.append(ParameterInfo(
                        name=param_spec["name"],
                        location=p_in,
                        required=param_spec.get("required", False),
                        schema_type=param_spec.get("type"),
                        description=param_spec.get("description"),
                    ))

            endpoints.append(EndpointInfo(
                method=method,
                path=path_url,
                operation_id=op_id,
                summary=summary,
                description=description,
                tags=tags,
                parameters=parameters,
                has_request_body=has_body,
                request_body_schema=body_schema,
            ))

    return endpoints


def _extract_type(schema: dict) -> str | None:
    if not schema:
        return None
    if "anyOf" in schema:
        types = [s.get("type", "any") for s in schema["anyOf"] if isinstance(s, dict)]
        return " | ".join(t for t in types if t) or None
    return schema.get("type")


def _resolve_schema_ref(schema: dict, full_spec: dict) -> dict:
    if "$ref" in schema:
        ref_path = schema["$ref"]
        parts = ref_path.lstrip("#/").split("/")
        resolved = full_spec
        for part in parts:
            resolved = resolved.get(part, {})
            if not resolved:
                break
        if resolved and isinstance(resolved, dict) and "$ref" in resolved:
            return _resolve_schema_ref(resolved, full_spec)
        return resolved if isinstance(resolved, dict) else {}
    return schema


def _extract_body_properties(body_schema: dict | None, full_spec: dict) -> list[dict]:
    if not body_schema:
        return []
    resolved = _resolve_schema_ref(body_schema, full_spec)
    properties = resolved.get("properties", {})
    required_fields = resolved.get("required", [])
    result: list[dict] = []
    for prop_name, prop_schema in properties.items():
        result.append({
            "name": prop_name,
            "type": prop_schema.get("type", "string"),
            "required": prop_name in required_fields,
            "default": prop_schema.get("default"),
            "description": prop_schema.get("title") or prop_schema.get("description") or "",
        })
    return result
