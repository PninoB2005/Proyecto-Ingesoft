"""Pruebas de los Casos_de_Uso de Categorías con dobles (Req 46.1, 46.5).

Los Repositorios y la Unit of Work se reemplazan por dobles de
``unittest.mock.create_autospec`` sobre los ``Protocol``. Cada prueba sigue
el patrón AAA y verifica el número de llamadas y los argumentos de los dobles.
"""

import copy
from unittest.mock import create_autospec

import pytest

from app.application.dto import CategoryCommand
from app.application.exceptions import ConflictError
from app.application.ports import UnitOfWork
from app.application.use_cases.categories.create_category import CreateCategory
from app.application.use_cases.categories.delete_category import DeleteCategory
from app.application.use_cases.categories.update_category import UpdateCategory
from app.domain.entities.category import Category
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.enums import MovementType


def _category(
    category_id: int,
    name: str = "Comida",
    type: MovementType = MovementType.GASTO,
    description: str | None = None,
    is_active: bool = True,
) -> Category:
    """Construye una Categoría persistida con el Identificador dado."""
    return Category(
        id=category_id,
        name=CategoryName.create(name),
        type=type,
        description=description,
        is_active=is_active,
    )


def _doubles():
    """Devuelve dobles con autospec del Repositorio de Categorías y de la UoW."""
    categories = create_autospec(CategoryRepository, instance=True)
    uow = create_autospec(UnitOfWork, instance=True)
    categories.add.side_effect = lambda category: category
    categories.update.side_effect = lambda category: category
    return categories, uow


def test_create_category_with_spaced_uppercase_name_conflicts_with_existing_and_does_not_add():
    # Arrange
    categories, uow = _doubles()
    categories.get_by_normalized_name.return_value = _category(1, "Comida")
    use_case = CreateCategory(categories, uow)
    cmd = CategoryCommand(name=" COMIDA ", type=MovementType.GASTO, description=None)

    # Act
    with pytest.raises(ConflictError):
        use_case.execute(cmd)

    # Assert
    categories.get_by_normalized_name.assert_called_once_with("comida")
    categories.add.assert_not_called()
    uow.commit.assert_not_called()


def test_update_category_with_its_own_normalized_name_is_accepted_and_keeps_id():
    # Arrange
    categories, uow = _doubles()
    current = _category(7, "Comida")
    categories.get_by_id.return_value = current
    categories.get_by_normalized_name.return_value = _category(7, "Comida")
    use_case = UpdateCategory(categories, uow)
    cmd = CategoryCommand(
        name=" COMIDA ", type=MovementType.GASTO, description="Supermercado"
    )

    # Act
    result = use_case.execute(7, cmd)

    # Assert
    categories.get_by_id.assert_called_once_with(7)
    categories.get_by_normalized_name.assert_called_once_with("comida")
    categories.is_referenced.assert_not_called()
    categories.update.assert_called_once()
    (saved,) = categories.update.call_args.args
    assert saved.id == 7
    assert saved.name.value == "COMIDA"
    assert saved.type is MovementType.GASTO
    assert saved.description == "Supermercado"
    assert saved.is_active is True
    assert result is saved
    uow.commit.assert_called_once_with()


def test_update_type_of_referenced_category_raises_conflict_without_update():
    # Arrange
    categories, uow = _doubles()
    current = _category(3, "Comida", MovementType.GASTO)
    snapshot = copy.deepcopy(current)
    categories.get_by_id.return_value = current
    categories.get_by_normalized_name.return_value = current
    categories.is_referenced.return_value = True
    use_case = UpdateCategory(categories, uow)
    cmd = CategoryCommand(name="Comida", type=MovementType.INGRESO, description=None)

    # Act
    with pytest.raises(ConflictError):
        use_case.execute(3, cmd)

    # Assert
    categories.get_by_id.assert_called_once_with(3)
    categories.is_referenced.assert_called_once_with(3)
    categories.update.assert_not_called()
    uow.commit.assert_not_called()
    assert current == snapshot


def test_delete_referenced_category_raises_conflict_with_digit_free_message_and_no_delete():
    # Arrange
    categories, uow = _doubles()
    category = _category(42, "Transporte")
    categories.get_by_id.return_value = category
    categories.is_referenced.return_value = True
    use_case = DeleteCategory(categories, uow)

    # Act
    with pytest.raises(ConflictError) as exc_info:
        use_case.execute(42)

    # Assert
    categories.get_by_id.assert_called_once_with(42)
    categories.is_referenced.assert_called_once_with(42)
    categories.delete.assert_not_called()
    uow.commit.assert_not_called()
    assert exc_info.value.message
    assert not any(ch.isdigit() for ch in exc_info.value.message)


def test_delete_unused_category_deletes_it_and_commits_once():
    # Arrange
    categories, uow = _doubles()
    category = _category(5, "Ocio")
    categories.get_by_id.return_value = category
    categories.is_referenced.return_value = False
    use_case = DeleteCategory(categories, uow)

    # Act
    result = use_case.execute(5)

    # Assert
    assert result is None
    categories.get_by_id.assert_called_once_with(5)
    categories.is_referenced.assert_called_once_with(5)
    categories.delete.assert_called_once_with(category)
    uow.commit.assert_called_once_with()
