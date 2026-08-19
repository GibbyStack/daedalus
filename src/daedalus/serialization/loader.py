import json
from pathlib import Path

from pydantic import ValidationError

from daedalus.schema.app import DaedalusApp
from daedalus.schema.project import DaedalusProject
from daedalus.schema.workspace import DaedalusWorkspace


class StateLoadError(Exception):
    pass


def _load_model(path: Path, model_cls: type):
    if not path.exists():
        raise StateLoadError(f"Archivo no encontrado: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise StateLoadError(f"JSON inválido en {path}: {e}") from e
    try:
        return model_cls.model_validate(data)
    except ValidationError as e:
        raise StateLoadError(f"Schema inválido en {path}: {e}") from e


def _save_model(model, path: Path, indent: int = 2) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    json_str = model.model_dump_json(indent=indent, by_alias=True, exclude_none=False)
    path.write_text(json_str + "\n", encoding="utf-8")
    return path


def load_workspace(path: str | Path = "~/.daedalus/workspace.json") -> DaedalusWorkspace:
    return _load_model(Path(path).expanduser(), DaedalusWorkspace)


def save_workspace(workspace: DaedalusWorkspace, path: str | Path = "~/.daedalus/workspace.json") -> Path:
    return _save_model(workspace, Path(path).expanduser())


def load_project(path: str | Path) -> DaedalusProject:
    return _load_model(Path(path), DaedalusProject)


def save_project(project: DaedalusProject, path: str | Path) -> Path:
    return _save_model(project, Path(path))


def load_app(path: str | Path) -> DaedalusApp:
    return _load_model(Path(path), DaedalusApp)


def save_app(app: DaedalusApp, path: str | Path) -> Path:
    return _save_model(app, Path(path))


def load_project_and_app(project_path: str | Path, app_name: str) -> tuple[DaedalusProject, DaedalusApp]:
    project_dir = Path(project_path)
    project = load_project(project_dir / ".daedalus" / "project.json")
    if app_name not in project.apps:
        raise StateLoadError(f"App '{app_name}' no encontrada en el proyecto '{project.name}'")
    app = load_app(project_dir / ".daedalus" / "apps" / f"{app_name}.json")
    return project, app


def load_apps_for_project(project_path: str | Path) -> dict[str, DaedalusApp]:
    project_dir = Path(project_path)
    project = load_project(project_dir / ".daedalus" / "project.json")
    apps = {}
    for app_name in project.apps:
        app_path = project_dir / ".daedalus" / "apps" / f"{app_name}.json"
        apps[app_name] = load_app(app_path)
    return apps


def init_project(name: str, directory: str | Path) -> tuple[DaedalusProject, Path]:
    directory = Path(directory).resolve()
    daedalus_dir = directory / ".daedalus"
    apps_dir = daedalus_dir / "apps"
    build_dir = directory / "build"

    daedalus_dir.mkdir(parents=True, exist_ok=True)
    apps_dir.mkdir(parents=True, exist_ok=True)
    build_dir.mkdir(parents=True, exist_ok=True)

    project = DaedalusProject(name=name)
    save_project(project, daedalus_dir / "project.json")
    return project, directory


def init_app(project: DaedalusProject, project_dir: str | Path, app_name: str) -> tuple[DaedalusApp, DaedalusProject]:
    project_dir = Path(project_dir)
    if app_name in project.apps:
        raise StateLoadError(f"La app '{app_name}' ya existe en el proyecto")
    app = DaedalusApp(name=app_name)
    save_app(app, project_dir / ".daedalus" / "apps" / f"{app_name}.json")
    project.add_app(app_name)
    save_project(project, project_dir / ".daedalus" / "project.json")
    return app, project


def create_or_load_workspace(path: str | Path = "~/.daedalus/workspace.json") -> DaedalusWorkspace:
    try:
        return load_workspace(path)
    except StateLoadError:
        ws = DaedalusWorkspace()
        save_workspace(ws, path)
        return ws
