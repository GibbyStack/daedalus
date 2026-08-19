from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from daedalus.compiler.openapi_parser import EndpointInfo, parse_openapi_file
from daedalus.schema.tools import ToolSet


@dataclass
class GeneratedFile:
    path: str
    content: str


@dataclass
class McpServerOutput:
    tool_set_name: str
    server_py: GeneratedFile
    requirements_txt: GeneratedFile


_RE_REWRITE = re.compile(r"/([A-Z])")

_PYTHON_KEYWORDS = {
    "False", "None", "True", "and", "as", "assert", "async", "await",
    "break", "class", "continue", "def", "del", "elif", "else", "except",
    "finally", "for", "from", "global", "if", "import", "in", "is",
    "lambda", "nonlocal", "not", "or", "pass", "raise", "return",
    "try", "while", "with", "yield",
}


def _to_snake_case(name: str) -> str:
    if not name:
        return "unnamed_tool"
    name = name.replace("-api", "").replace("-", "_")
    name = _RE_REWRITE.sub(lambda m: f"_{m.group(1).lower()}", name)
    parts = _split_camel(name)
    return "_".join(p.lower() for p in parts if p).strip("_")


def _split_camel(name: str) -> list[str]:
    parts: list[str] = []
    current = ""
    for ch in name:
        if ch.isupper() and current and current[-1].islower():
            parts.append(current)
            current = ch
        elif ch == "_":
            if current:
                parts.append(current)
            current = ""
        else:
            current += ch
    if current:
        parts.append(current)
    return parts


def _extract_path_params(path: str) -> list[str]:
    return re.findall(r"\{(\w+)\}", path)


def _sanitize_arg(name: str) -> str:
    name = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    if name[0].isdigit():
        name = "_" + name
    if name in _PYTHON_KEYWORDS:
        name = name + "_"
    return name


_JSON_TO_PYTHON = {
    "string": "str",
    "number": "float",
    "integer": "int",
    "boolean": "bool",
    "array": "list",
    "object": "dict",
}


def _python_type(json_type: str) -> str:
    return _JSON_TO_PYTHON.get(json_type, "str")


def _format_body_args(body_properties: list[dict]) -> str:
    parts: list[str] = []
    for prop in body_properties:
        name = _sanitize_arg(prop["name"])
        ptype = _python_type(prop["type"])
        default = prop.get("default")
        if default is not None:
            parts.append(f'{name}: {ptype} = {json.dumps(default, ensure_ascii=False)}')
        elif not prop["required"]:
            parts.append(f'{name}: {ptype} | None = None')
        else:
            parts.append(f'{name}: {ptype}')
    return ", ".join(parts)


def _generate_tool_description(endpoint: EndpointInfo) -> str:
    summary = endpoint.summary or endpoint.operation_id or f"{endpoint.method.upper()} {endpoint.path}"
    if not endpoint.body_properties:
        return summary
    prop_strs: list[str] = []
    for prop in endpoint.body_properties:
        name = _sanitize_arg(prop["name"])
        ptype = prop["type"]
        req = "required" if prop["required"] else "optional"
        extras: list[str] = []
        default = prop.get("default")
        if default is not None:
            extras.append(f"default: {json.dumps(default, ensure_ascii=False)}")
        desc = prop.get("description", "")
        if desc and desc.lower() != name.lower():
            extras.append(desc)
        extra_str = f", {', '.join(extras)}" if extras else ""
        prop_strs.append(f"{name} ({ptype}, {req}{extra_str})")
    return f"{summary} — {', '.join(prop_strs)}"
def _format_function_args(endpoint: EndpointInfo) -> str:
    args: list[str] = []
    path_params = set(_extract_path_params(endpoint.path))

    for p in endpoint.parameters:
        if p.location == "path" and p.name in path_params:
            args.append(f"{_sanitize_arg(p.name)}: str")

    for p in endpoint.parameters:
        if p.location == "query":
            args.append(f"{_sanitize_arg(p.name)}: str | None = None")

    for p in endpoint.parameters:
        if p.location == "header":
            args.append(f"{_sanitize_arg(p.name)}: str | None = None")

    if endpoint.body_properties:
        body_str = _format_body_args(endpoint.body_properties)
        if body_str:
            args.append(body_str)
    elif endpoint.has_request_body:
        args.append("body: dict")

    if not args:
        return ""
    return ", ".join(args)


def _build_url_expr(path: str) -> str:
    path_params = _extract_path_params(path)
    if not path_params:
        return f'f"{{TARGET}}{path}"'
    fmt_path = path
    for p in path_params:
        fmt_path = fmt_path.replace(f"{{{p}}}", "{" + _sanitize_arg(p) + "}")
    return f'f"{{TARGET}}{fmt_path}"'


def _generate_tool_function(endpoint: EndpointInfo) -> str:
    func_name = _to_snake_case(endpoint.operation_id or f"{endpoint.method}_{endpoint.path}")
    func_args = _format_function_args(endpoint)
    method = endpoint.method.lower()
    url_expr = _build_url_expr(endpoint.path)

    description = _generate_tool_description(endpoint)

    has_query = any(p.location == "query" for p in endpoint.parameters)
    has_headers = any(p.location == "header" for p in endpoint.parameters)

    body_lines = ""
    if endpoint.body_properties:
        json_parts = []
        for prop in endpoint.body_properties:
            arg = _sanitize_arg(prop["name"])
            json_parts.append(f'"{prop["name"]}": {arg}')
        body_lines = f'\n    kwargs["json"] = {{{", ".join(json_parts)}}}'
    elif endpoint.has_request_body:
        body_lines = "\n    kwargs[\"json\"] = body"

    query_lines = ""
    if has_query:
        query_parts = ["    params = {}"]
        for p in endpoint.parameters:
            if p.location == "query":
                arg = _sanitize_arg(p.name)
                query_parts.append(f'    if {arg} is not None:\n        params["{p.name}"] = {arg}')
        query_parts.append("    kwargs[\"params\"] = params")
        query_lines = "\n" + "\n".join(query_parts)

    header_lines = ""
    if has_headers:
        header_parts = ["    headers = {}"]
        for p in endpoint.parameters:
            if p.location == "header":
                arg = _sanitize_arg(p.name)
                header_parts.append(f'    if {arg} is not None:\n        headers["{p.name}"] = {arg}')
        header_parts.append("    kwargs[\"headers\"] = headers")
        header_lines = "\n" + "\n".join(header_parts)

    return f'''
@mcp.tool(description={json.dumps(description, ensure_ascii=False)})
async def {func_name}({func_args}) -> dict:
    kwargs = {{}}{header_lines}{query_lines}{body_lines}
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.{method}({url_expr}, **kwargs)
        resp.raise_for_status()
        return resp.json()
'''


def generate_mcp_server(
    tool_set: ToolSet,
    endpoints: list[EndpointInfo],
) -> McpServerOutput:
    header_parts = [
        "from fastmcp import FastMCP",
        "import httpx",
        "import os",
        "import asyncio",
        "",
    ]
    header = "\n".join(header_parts)

    target_default = tool_set.target_api_url or "http://localhost:8000"
    if target_default.startswith("$"):
        env_var = target_default[1:]
        target_line = f'TARGET = os.getenv("{env_var}", "")'
    else:
        target_line = f'TARGET = os.getenv("TARGET_API_URL", "{target_default}")'

    tool_functions = "".join(_generate_tool_function(ep) for ep in endpoints)

    server_code = f"""{header}
mcp = FastMCP("{tool_set.name}")
{target_line}
{tool_functions}
if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    asyncio.run(mcp.run_http_async(
        transport="streamable-http",
        host="0.0.0.0",
        port=port,
        allowed_origins=["*"],
    ))
"""

    return McpServerOutput(
        tool_set_name=tool_set.name,
        server_py=GeneratedFile(path="server.py", content=server_code),
        requirements_txt=GeneratedFile(path="requirements.txt", content="fastmcp\nhttpx\n"),
    )


def generate_mcp_server_from_tool_set(
    tool_set: ToolSet,
    project_dir: Path,
) -> McpServerOutput | None:
    if not tool_set.source_path:
        return None
    if tool_set.source != "openapi":
        return None

    source_path = Path(tool_set.source_path)
    if not source_path.is_absolute():
        source_path = project_dir / source_path
    if not source_path.exists():
        raise FileNotFoundError(f"Archivo OpenAPI no encontrado: {source_path}")

    all_endpoints = parse_openapi_file(str(source_path))

    if tool_set.endpoints:
        selected_ids = {ep.operation_id for ep in tool_set.endpoints if ep.selected}
        selected_endpoints = [ep for ep in all_endpoints if ep.operation_id in selected_ids]
    else:
        selected_endpoints = all_endpoints

    return generate_mcp_server(tool_set, selected_endpoints)
