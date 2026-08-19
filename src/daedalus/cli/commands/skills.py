import shutil
from pathlib import Path

import click
from rich.console import Console

from daedalus.cli.context import cli_context
from daedalus.schema.skill import Skill
from daedalus.serialization import load_apps_for_project, save_app

console = Console()


def _skills_dir() -> Path:
    return cli_context.project_dir / "skills"


def _write_skill_md(skill: Skill, skills_dir: Path) -> Path:
    skill_dir = skills_dir / skill.name
    skill_dir.mkdir(parents=True, exist_ok=True)
    frontmatter = [
        "---",
        f"name: {skill.name}",
        f"description: {skill.description}",
    ]
    if skill.license:
        frontmatter.append(f"license: {skill.license}")
    if skill.allowed_tools:
        frontmatter.append(f"allowed-tools: {skill.allowed_tools}")
    frontmatter.append("---")
    content = "\n".join(frontmatter) + "\n\n" + skill.instructions.strip() + "\n"
    md_path = skill_dir / "SKILL.md"
    md_path.write_text(content, encoding="utf-8")
    return skill_dir


@click.group()
def skills():
    """Gestiona skills Agent Skills (ADK) del proyecto y su linkeo a apps."""


@skills.command("add")
@click.argument("name")
@click.option("--description", "-d", required=True, help="Qué hace el skill y cuándo usarlo")
@click.option("--instructions", "-i", default="", help="Cuerpo de instrucciones del SKILL.md (Markdown)")
@click.option("--license", "license_name", default=None, help="Licencia (opcional)")
def skills_add(name: str, description: str, instructions: str, license_name: str | None):
    """Agrega un skill al proyecto y escribe su SKILL.md."""
    project = cli_context.project

    if project.get_skill(name):
        console.print(f"[yellow]⚠[/] El skill '{name}' ya existe en el proyecto.")
        return

    try:
        skill = Skill(
            name=name,
            description=description,
            instructions=instructions or (
                f"Skill '{name}': {description}\n\n"
                "Define aquí las instrucciones paso a paso de cómo usar este skill."
            ),
            license=license_name,
        )
    except ValueError as exc:
        console.print(f"[red]✖[/] {exc}")
        return

    skill_dir = _write_skill_md(skill, _skills_dir())
    project.add_skill_def(skill)
    cli_context.save_project()
    console.print(f"[green]✔[/] Skill '{name}' agregado al proyecto.")
    console.print(f"[dim]    SKILL.md escrito en {skill_dir}[/]")


@skills.command("link")
@click.argument("name")
def skills_link(name: str):
    """Linkea un skill del proyecto a la app actual."""
    project = cli_context.project
    daedalus_app = cli_context.app

    if project.get_skill(name) is None:
        console.print(f"[red]✖[/] El skill '{name}' no existe en el proyecto. Usa 'skills add' primero.")
        return

    daedalus_app.link_skill(name)
    cli_context.save_app()
    console.print(f"[green]✔[/] Skill '{name}' linkeado a la app '{daedalus_app.name}'.")


@skills.command("unlink")
@click.argument("name")
def skills_unlink(name: str):
    """Quita el linkeo de un skill de la app actual."""
    daedalus_app = cli_context.app

    if daedalus_app.unlink_skill(name):
        cli_context.save_app()
        console.print(f"[green]✔[/] Skill '{name}' deslinkeado de la app '{daedalus_app.name}'.")
    else:
        console.print(f"[yellow]⚠[/] El skill '{name}' no está linkeado a esta app.")


@skills.command("show")
@click.argument("name")
def skills_show(name: str):
    """Muestra el contenido del SKILL.md de un skill."""
    project = cli_context.project
    skill = project.get_skill(name)

    if skill is None:
        console.print(f"[yellow]⚠[/] Skill '{name}' no encontrado en el proyecto.")
        return

    md_path = _skills_dir() / name / "SKILL.md"
    console.print(f"[bold]{skill.name}[/] — [dim]{skill.description}[/]")
    if md_path.exists():
        console.print(md_path.read_text(encoding="utf-8"))


@skills.command("list")
def skills_list():
    """Lista los skills del proyecto (o los linkeados a la app si usas -a)."""
    project = cli_context.project

    if cli_context.app_name:
        app = cli_context.app
        if not app.skills:
            console.print("[dim]No hay skills linkeados a esta app.[/]")
            return
        console.print(f"[bold]Skills de '{app.name}' ({len(app.skills)}):[/]")
        for name in app.skills:
            skill = project.get_skill(name)
            detail = f" — [dim]{skill.description}[/]" if skill else " — [red]no existe en el proyecto[/]"
            console.print(f"  • {name}{detail}")
        return

    if not project.skills:
        console.print("[dim]No hay skills definidos en el proyecto.[/]")
        return

    console.print(f"[bold]Skills del proyecto ({len(project.skills)}):[/]")
    for skill in project.skills:
        console.print(f"  • [bold]{skill.name}[/] — [dim]{skill.description}[/]")


@skills.command("remove")
@click.argument("name")
@click.option("--yes", "-y", is_flag=True, help="Confirmar eliminación sin preguntar")
def skills_remove(name: str, yes: bool):
    """Elimina un skill del proyecto (directorio + linkeos + vínculos de agentes)."""
    project = cli_context.project

    if project.get_skill(name) is None:
        console.print(f"[yellow]⚠[/] Skill '{name}' no encontrado en el proyecto.")
        return

    if not yes:
        console.print(f"[yellow]⚠[/] Esto eliminará el skill '[bold]{name}[/]', su directorio y todas sus referencias.")
        if not click.confirm("¿Estás seguro?"):
            console.print("[dim]Cancelado.[/]")
            return

    project.remove_skill_def(name)
    cli_context.save_project()

    skill_dir = _skills_dir() / name
    if skill_dir.exists():
        shutil.rmtree(skill_dir)

    apps = load_apps_for_project(cli_context.project_dir)
    for app_name, app in apps.items():
        changed = app.unlink_skill(name)
        for agent in app.agents:
            if agent.remove_skill(name):
                changed = True
        if changed:
            save_app(app, cli_context.project_dir / ".daedalus" / "apps" / f"{app_name}.json")

    console.print(f"[green]✔[/] Skill '{name}' eliminado del proyecto y desvinculado de todas las apps.")


__all__ = ["skills"]
