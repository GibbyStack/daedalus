import json
from pathlib import Path

from pydantic import ValidationError

from daedalus.schema.app import DaedalusApp
from daedalus.schema.project import DaedalusProject
from daedalus.schema.workspace import DaedalusWorkspace


class ValidationResult:
    def __init__(self, is_valid: bool, errors: list[str] | None = None):
        self.is_valid = is_valid
        self.errors = errors or []

    def __bool__(self) -> bool:
        return self.is_valid

    def __repr__(self) -> str:
        if self.is_valid:
            return "ValidationResult(valid=True)"
        return f"ValidationResult(valid=False, errors={self.errors})"


def _validate_model(data: dict | str, model_cls: type) -> ValidationResult:
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except json.JSONDecodeError as e:
            return ValidationResult(False, [f"JSON inválido: {e}"])
    try:
        model_cls.model_validate(data)
        return ValidationResult(True)
    except ValidationError as e:
        errors = [f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']}" for err in e.errors()]
        return ValidationResult(False, errors)


def _validate_file(path: Path, model_cls: type) -> ValidationResult:
    if not path.exists():
        return ValidationResult(False, [f"Archivo no encontrado: {path}"])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return ValidationResult(False, [f"JSON inválido en {path}: {e}"])
    return _validate_model(data, model_cls)


def validate_workspace(data: dict | str) -> ValidationResult:
    return _validate_model(data, DaedalusWorkspace)


def validate_workspace_file(path: str | Path) -> ValidationResult:
    return _validate_file(Path(path), DaedalusWorkspace)


def validate_project(data: dict | str) -> ValidationResult:
    return _validate_model(data, DaedalusProject)


def validate_project_file(path: str | Path) -> ValidationResult:
    return _validate_file(Path(path), DaedalusProject)


def validate_app(data: dict | str) -> ValidationResult:
    return _validate_model(data, DaedalusApp)


def validate_app_file(path: str | Path) -> ValidationResult:
    return _validate_file(Path(path), DaedalusApp)


def export_json_schema(model: str = "project") -> dict:
    schemas = {
        "workspace": DaedalusWorkspace,
        "project": DaedalusProject,
        "app": DaedalusApp,
    }
    if model not in schemas:
        raise ValueError(f"Modelo desconocido: {model}. Opciones: {list(schemas.keys())}")
    return schemas[model].model_json_schema()
