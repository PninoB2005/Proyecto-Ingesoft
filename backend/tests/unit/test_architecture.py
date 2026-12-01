"""Prueba de arquitectura: el Dominio y la aplicación no dependen de fuera (Req 39)."""

import ast
import sys
from pathlib import Path

_APP = Path(__file__).resolve().parents[2] / "app"
_FORBIDDEN = {
    "fastapi",
    "starlette",
    "sqlalchemy",
    "pydantic",
    "pydantic_settings",
    "jwt",
    "pwdlib",
}
_FORBIDDEN_PACKAGES = {"app.core", "app.infrastructure", "app.presentation"}


def _imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.append(node.module)
    return names


def _top_package(module: str) -> str:
    return module.split(".")[0]


def _files(layer: str) -> list[Path]:
    return list((_APP / layer).rglob("*.py"))


def test_domain_and_application_do_not_import_frameworks():
    # Arrange
    files = _files("domain") + _files("application")
    assert files, "No se encontraron archivos del Dominio ni de la aplicación."

    # Act
    violations = []
    for path in files:
        for module in _imports(path):
            top = _top_package(module)
            if top in _FORBIDDEN:
                violations.append((path.name, module))
            if any(module == pkg or module.startswith(pkg + ".") for pkg in _FORBIDDEN_PACKAGES):
                violations.append((path.name, module))

    # Assert
    assert violations == []


def test_domain_does_not_import_application():
    # Arrange
    files = _files("domain")
    assert files

    # Act
    violations = [
        (path.name, module)
        for path in files
        for module in _imports(path)
        if module == "app.application" or module.startswith("app.application.")
    ]

    # Assert
    assert violations == []


def test_non_app_imports_are_stdlib():
    # Arrange
    files = _files("domain") + _files("application")

    # Act
    violations = []
    for path in files:
        for module in _imports(path):
            top = _top_package(module)
            if top == "app":
                continue
            if top not in sys.stdlib_module_names:
                violations.append((path.name, module))

    # Assert
    assert violations == []
