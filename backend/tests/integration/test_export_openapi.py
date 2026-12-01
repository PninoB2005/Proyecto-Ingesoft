"""Pruebas de la exportación de OpenAPI (Req 50)."""

from pathlib import Path

import yaml

from app.cli.export_openapi import export_openapi


def test_export_is_deterministic_and_matches_openapi_json(app, client, tmp_path: Path):
    # Arrange
    first = tmp_path / "a" / "openapi.yaml"
    second = tmp_path / "b" / "openapi.yaml"

    # Act
    export_openapi(app, first)
    export_openapi(app, second)
    loaded = yaml.safe_load(first.read_text(encoding="utf-8"))
    from_json = client.get("/openapi.json").json()

    # Assert
    assert first.read_bytes() == second.read_bytes()
    assert loaded == from_json
