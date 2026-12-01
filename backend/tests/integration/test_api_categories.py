"""Pruebas de la API de Categorías (Req 7, 8, 9, 31)."""

from tests.conftest import create_category


def _cat_body(name="Comida", type_="GASTO", description=None):
    return {"name": name, "type": type_, "description": description}


def _update_body(name="Comida", type_="GASTO", description=None, is_active=True):
    return {
        "name": name,
        "type": type_,
        "description": description,
        "is_active": is_active,
    }


def _tx(client, headers, category_id, type_="GASTO"):
    return client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "type": type_,
            "amount": "5.00",
            "category_id": category_id,
            "transaction_date": "2025-06-15",
            "description": None,
        },
    )


def test_list_shows_all_ordered_and_visible_to_user(client, user_headers, admin_headers):
    # Arrange
    create_category(client, admin_headers, "Zapatos", "GASTO")
    create_category(client, admin_headers, "Comida", "GASTO")
    create_category(client, admin_headers, "Alquiler", "GASTO")

    # Act
    response = client.get("/api/v1/categories", headers=user_headers)

    # Assert
    assert response.status_code == 200
    names = [c["name"] for c in response.json()]
    assert names == ["Alquiler", "Comida", "Zapatos"]


def test_get_200_and_404(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")

    # Act
    found = client.get(f"/api/v1/categories/{cat}", headers=user_headers)
    missing = client.get("/api/v1/categories/999999", headers=user_headers)

    # Assert
    assert found.status_code == 200
    assert missing.status_code == 404


def test_create_by_admin_201(client, admin_headers):
    # Arrange / Act
    response = client.post(
        "/api/v1/categories", headers=admin_headers, json=_cat_body("Comida")
    )

    # Assert
    assert response.status_code == 201
    assert response.json()["is_active"] is True


def test_duplicate_normalized_name_is_409(client, admin_headers):
    # Arrange
    client.post("/api/v1/categories", headers=admin_headers, json=_cat_body("Comida"))

    # Act
    response = client.post(
        "/api/v1/categories", headers=admin_headers, json=_cat_body(" comida ")
    )

    # Assert
    assert response.status_code == 409


def test_long_name_is_400(client, admin_headers):
    # Arrange / Act
    response = client.post(
        "/api/v1/categories", headers=admin_headers, json=_cat_body("x" * 51)
    )

    # Assert
    assert response.status_code == 400


def test_invalid_type_and_string_is_active_are_422(client, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")

    # Act
    bad_type = client.post(
        "/api/v1/categories", headers=admin_headers, json=_cat_body("Otra", "OTRO")
    )
    bad_active = client.put(
        f"/api/v1/categories/{cat}",
        headers=admin_headers,
        json={"name": "Comida", "type": "GASTO", "description": None, "is_active": "true"},
    )

    # Assert
    assert bad_type.status_code == 422
    assert bad_active.status_code == 422


def test_update_keeps_id(client, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")

    # Act
    response = client.put(
        f"/api/v1/categories/{cat}",
        headers=admin_headers,
        json=_update_body(name="Comida rica"),
    )

    # Assert
    assert response.status_code == 200
    assert response.json()["id"] == cat


def test_rename_to_other_name_is_409(client, admin_headers):
    # Arrange
    create_category(client, admin_headers, "Comida", "GASTO")
    other = create_category(client, admin_headers, "Transporte", "GASTO")

    # Act
    response = client.put(
        f"/api/v1/categories/{other}",
        headers=admin_headers,
        json=_update_body(name="Comida"),
    )

    # Assert
    assert response.status_code == 409


def test_deactivate_blocks_assignment_and_reactivate_allows(
    client, user_headers, admin_headers
):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    _tx(client, user_headers, cat)

    # Act
    client.put(
        f"/api/v1/categories/{cat}", headers=admin_headers, json=_update_body(is_active=False)
    )
    blocked = _tx(client, user_headers, cat)
    kept = client.get("/api/v1/transactions", headers=user_headers).json()
    client.put(
        f"/api/v1/categories/{cat}", headers=admin_headers, json=_update_body(is_active=True)
    )
    allowed = _tx(client, user_headers, cat)

    # Assert
    assert blocked.status_code == 400
    assert len(kept) == 1
    assert allowed.status_code == 201


def test_delete_unused_204_and_in_use_409_without_digits(
    client, user_headers, admin_headers
):
    # Arrange
    unused = create_category(client, admin_headers, "Vacía", "GASTO")
    in_use = create_category(client, admin_headers, "Comida", "GASTO")
    _tx(client, user_headers, in_use)

    # Act
    deleted = client.delete(f"/api/v1/categories/{unused}", headers=admin_headers)
    blocked = client.delete(f"/api/v1/categories/{in_use}", headers=admin_headers)

    # Assert
    assert deleted.status_code == 204
    assert blocked.status_code == 409
    assert not any(ch.isdigit() for ch in blocked.json()["message"])


def test_type_change_in_use_is_409(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    _tx(client, user_headers, cat)

    # Act
    response = client.put(
        f"/api/v1/categories/{cat}",
        headers=admin_headers,
        json=_update_body(type_="INGRESO"),
    )

    # Assert
    assert response.status_code == 409
