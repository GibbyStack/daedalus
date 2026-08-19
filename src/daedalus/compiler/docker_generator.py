from __future__ import annotations

from dataclasses import dataclass

from daedalus.schema.project import DaedalusProject
from daedalus.schema.tools import ToolSet


@dataclass
class GeneratedFile:
    path: str
    content: str


@dataclass
class DockerOutput:
    dockerfiles: list[GeneratedFile]
    compose: GeneratedFile


DOCKERFILE_TEMPLATE = '''FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py .
EXPOSE {port}
CMD ["fastmcp", "run", "server.py"]
'''


def _generate_dockerfile(tool_set: ToolSet, port: int) -> GeneratedFile:
    return GeneratedFile(
        path=f"{tool_set.name}/Dockerfile",
        content=DOCKERFILE_TEMPLATE.format(port=port),
    )


def _generate_compose(
    tool_sets: list[ToolSet],
    project: DaedalusProject,
    first_port: int = 8080,
) -> GeneratedFile:
    services_yaml = _build_services(tool_sets, project, first_port)
    compose = f"""version: "3.8"

services:
{services_yaml}

networks:
  daedalus-mcp:
    driver: bridge
"""
    return GeneratedFile(path="docker-compose.mcp.yaml", content=compose)


def _build_services(
    tool_sets: list[ToolSet],
    project: DaedalusProject,
    first_port: int = 8080,
) -> str:
    services: list[str] = []
    env_lines = [f'      {ev.key}: "${{{ev.key}}}"' for ev in project.environment]

    for idx, ts in enumerate(tool_sets):
        port = ts.docker_port or (first_port + idx)
        service_env = list(env_lines)

        if ts.target_api_url:
            if ts.target_api_url.startswith("$"):
                env_var = ts.target_api_url[1:]
            else:
                env_var = "TARGET_API_URL"
                service_env.append(f'      {env_var}: "{ts.target_api_url}"')
            service_env.append(f'      {env_var}: "${{{env_var}}}"')

        service = f"""  {ts.name}:
    build:
      context: ./{ts.name}
    ports:
      - "{port}:{port}"
    environment:
{chr(10).join(service_env) or '      {}'}
    networks:
      - daedalus-mcp
    restart: unless-stopped"""
        services.append(service)

    return "\n".join(services)


def get_app_tool_sets(
    project: DaedalusProject,
    agent_tool_names: set[str],
) -> list[ToolSet]:
    result: list[ToolSet] = []
    for ts in project.tool_sets:
        if ts.source != "openapi":
            continue
        if not ts.endpoints:
            continue
        if ts.name in agent_tool_names:
            result.append(ts)
    return result


def generate_docker_for_app(
    project: DaedalusProject,
    agent_tool_names: set[str],
) -> DockerOutput | None:
    tool_sets = get_app_tool_sets(project, agent_tool_names)
    if not tool_sets:
        return None

    dockerfiles: list[GeneratedFile] = []
    for idx, ts in enumerate(tool_sets):
        port = ts.docker_port or (8080 + idx)
        dockerfiles.append(_generate_dockerfile(ts, port))

    compose = _generate_compose(tool_sets, project, first_port=8080)

    return DockerOutput(dockerfiles=dockerfiles, compose=compose)
