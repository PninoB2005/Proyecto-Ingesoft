"""Exporta la Documentación_OpenAPI a YAML (Req 50).

Se ejecuta con ``python -m app.cli.export_openapi`` desde ``backend/``. Escribe
``docs/openapi.yaml`` en la raíz del Repositorio_Git. La serialización es
determinista (``sort_keys=True``, ``\n`` como salto de línea), de modo que dos
ejecuciones sin cambios producen archivos idénticos (Req 50.2, 50.3).
"""

from pathlib import Path

import yaml
from fastapi import FastAPI

from app.main import create_app

_REPO_ROOT = Path(__file__).resolve().parents[3]
_OUTPUT = _REPO_ROOT / "docs" / "openapi.yaml"


def export_openapi(app: FastAPI, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = yaml.safe_dump(app.openapi(), sort_keys=True, allow_unicode=True)
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(content)


def main() -> None:
    export_openapi(create_app(), _OUTPUT)


if __name__ == "__main__":
    main()
