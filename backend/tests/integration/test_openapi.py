"""Pruebas de la Documentación_OpenAPI (Req 49)."""

PUBLIC = {
    ("/api/v1/auth/register", "post"),
    ("/api/v1/auth/login", "post"),
}


def test_openapi_metadata(client):
    # Arrange / Act
    schema = client.get("/openapi.json").json()

    # Assert
    assert schema["info"]["title"] == "Budgetly API"
    assert schema["info"]["version"] == "1.0.0"
    assert schema["info"]["description"]


def test_security_scheme_is_bearer_jwt(client):
    # Arrange / Act
    schema = client.get("/openapi.json").json()

    # Assert
    schemes = schema["components"]["securitySchemes"]
    scheme = next(iter(schemes.values()))
    assert scheme["type"] == "http"
    assert scheme["scheme"] == "bearer"
    assert scheme["bearerFormat"] == "JWT"


def test_security_applied_only_to_protected_operations(client):
    # Arrange
    schema = client.get("/openapi.json").json()

    # Act
    protected = 0
    public = 0
    for path, methods in schema["paths"].items():
        for method, op in methods.items():
            if (path, method) in PUBLIC:
                assert "security" not in op or not op["security"]
                public += 1
            elif op.get("security"):
                protected += 1

    # Assert
    assert protected == 23
    assert public == 2


def test_has_25_operations_and_six_tags(client):
    # Arrange / Act
    schema = client.get("/openapi.json").json()

    # Assert
    total = sum(len(methods) for methods in schema["paths"].values())
    assert total == 25
    tags = {t["name"] for t in schema["tags"]}
    assert tags == {"auth", "transactions", "budgets", "categories", "dashboard", "admin"}


def test_request_bodies_have_examples(client):
    # Arrange
    schema = client.get("/openapi.json").json()

    # Act / Assert
    for path, methods in schema["paths"].items():
        for method, op in methods.items():
            body = op.get("requestBody")
            if body:
                media = body["content"]["application/json"]
                schema_ref = media.get("schema", {})
                # El ejemplo vive en el esquema (json_schema_extra) o en el media type.
                assert "example" in media or "$ref" in schema_ref or "example" in schema_ref


def test_docs_and_redoc_available(client):
    # Arrange / Act
    docs = client.get("/docs")
    redoc = client.get("/redoc")

    # Assert
    assert docs.status_code == 200
    assert redoc.status_code == 200
