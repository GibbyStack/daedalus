import click

from daedalus.cli.context import cli_context


@click.group()
@click.option("--project", "-p", default=None, help="Nombre del proyecto sobre el que operar")
@click.option("--app", "-a", default=None, help="Nombre de la app sobre la que operar")
@click.pass_context
def main(click_ctx: click.Context, project: str | None, app: str | None):
    """Daedalus - Agent-Infrastructure-as-Code (AaC) platform."""
    click_ctx.ensure_object(dict)
    click_ctx.obj["project"] = project
    click_ctx.obj["app"] = app
    cli_context.project_name = project
    if app:
        cli_context._app_name = app


from daedalus.cli.commands.a2a_cli import a2a  # noqa: E402
from daedalus.cli.commands.agent import agents  # noqa: E402
from daedalus.cli.commands.app import app  # noqa: E402
from daedalus.cli.commands.artifacts_cli import artifacts  # noqa: E402
from daedalus.cli.commands.build import build  # noqa: E402
from daedalus.cli.commands.callbacks_cli import callbacks  # noqa: E402
from daedalus.cli.commands.code_exec import code_exec  # noqa: E402
from daedalus.cli.commands.core import context_group, env, init, project, status  # noqa: E402
from daedalus.cli.commands.evaluation_cli import evaluation  # noqa: E402
from daedalus.cli.commands.grounding_cli import grounding  # noqa: E402
from daedalus.cli.commands.guardrails import guardrails  # noqa: E402
from daedalus.cli.commands.memory import memory  # noqa: E402
from daedalus.cli.commands.model import model  # noqa: E402
from daedalus.cli.commands.planning_cli import planning  # noqa: E402
from daedalus.cli.commands.run import run  # noqa: E402
from daedalus.cli.commands.session import session  # noqa: E402
from daedalus.cli.commands.skills import skills  # noqa: E402
from daedalus.cli.commands.state import state  # noqa: E402
from daedalus.cli.commands.streaming_cli import streaming  # noqa: E402
from daedalus.cli.commands.tools import tools  # noqa: E402
from daedalus.cli.commands.trace import trace  # noqa: E402
from daedalus.cli.commands.validate import validate  # noqa: E402
from daedalus.cli.commands.workflow import workflow  # noqa: E402
from daedalus.cli.commands.workspace import workspace  # noqa: E402

main.add_command(init)
main.add_command(status)
main.add_command(env)
main.add_command(project)
main.add_command(workspace)
main.add_command(app)
main.add_command(state)
main.add_command(memory)
main.add_command(tools)
main.add_command(agents)
main.add_command(workflow)
main.add_command(session)
main.add_command(model)
main.add_command(guardrails)
main.add_command(trace)
main.add_command(build)
main.add_command(run)
main.add_command(skills)
main.add_command(callbacks)
main.add_command(artifacts)
main.add_command(code_exec)
main.add_command(planning)
main.add_command(a2a)
main.add_command(streaming)
main.add_command(evaluation)
main.add_command(grounding)
main.add_command(context_group, name="context")
main.add_command(validate)

if __name__ == "__main__":
    main()
