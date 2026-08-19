from pathlib import Path

from daedalus.schema.app import DaedalusApp
from daedalus.schema.project import DaedalusProject
from daedalus.schema.workspace import DaedalusWorkspace
from daedalus.serialization import (
    create_or_load_workspace,
    load_app,
    load_project,
    save_app,
    save_project,
    save_workspace,
)

DEFAULT_PROJECTS_PATH = Path("/Users/carlos/daedalus/projects")
WORKSPACE_PATH = Path.home() / ".daedalus" / "workspace.json"


class CliContext:
    def __init__(self):
        self._workspace: DaedalusWorkspace | None = None
        self._project: DaedalusProject | None = None
        self._project_dir: Path | None = None
        self._app: DaedalusApp | None = None
        self._app_name: str | None = None
        self.project_name: str | None = None

    @property
    def workspace(self) -> DaedalusWorkspace:
        if self._workspace is None:
            self._workspace = create_or_load_workspace(WORKSPACE_PATH)
        return self._workspace

    @property
    def project(self) -> DaedalusProject:
        if self._project is None:
            self.detect_project()
            if self._project is None:
                msg = "No se encontró un proyecto Daedalus. Usa 'daedalus init <nombre>' o 'daedalus -p <proyecto>'."
                raise RuntimeError(msg)
        return self._project

    @property
    def project_dir(self) -> Path:
        if self._project_dir is None:
            self.detect_project()
            if self._project_dir is None:
                raise RuntimeError("No se encontró un proyecto Daedalus.")
        return self._project_dir

    @property
    def app(self) -> DaedalusApp:
        if self._app is None and self._app_name:
            app_path = self.project_dir / ".daedalus" / "apps" / f"{self._app_name}.json"
            if app_path.exists():
                self._app = load_app(app_path)
        if self._app is None:
            raise RuntimeError("No se encontró la app. Usa -a <app> para especificar una.")
        return self._app

    @property
    def app_name(self) -> str | None:
        return self._app_name

    def set_app(self, name: str) -> "CliContext":
        self._app_name = name
        self._app = None
        return self

    def detect_project(self) -> bool:
        if self.project_name:
            ws = self.workspace
            ref = ws.get_project(self.project_name)
            if ref:
                project_file = Path(ref.path) / ".daedalus" / "project.json"
                if project_file.exists():
                    self._project = load_project(project_file)
                    self._project_dir = Path(ref.path)
                    return True

        current = Path.cwd()
        for parent in [current, *current.parents]:
            project_file = parent / ".daedalus" / "project.json"
            if project_file.exists():
                self._project = load_project(project_file)
                self._project_dir = parent
                return True
        return False

    def save_project(self) -> None:
        if self._project and self._project_dir:
            save_project(self._project, self._project_dir / ".daedalus" / "project.json")

    def save_app(self) -> None:
        if self._app and self._app_name:
            apps_dir = self.project_dir / ".daedalus" / "apps"
            apps_dir.mkdir(parents=True, exist_ok=True)
            save_app(self._app, apps_dir / f"{self._app_name}.json")
            if self._app_name not in self.project.apps:
                self.project.add_app(self._app_name)
                self.save_project()

    def save_workspace(self) -> None:
        if self._workspace:
            save_workspace(self._workspace, WORKSPACE_PATH)


cli_context = CliContext()
