"""Router de Categorías (Req 8, 31)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.application.dto import CategoryCommand
from app.application.use_cases.categories.create_category import CreateCategory
from app.application.use_cases.categories.delete_category import DeleteCategory
from app.application.use_cases.categories.get_category import GetCategory
from app.application.use_cases.categories.list_categories import ListCategories
from app.application.use_cases.categories.update_category import UpdateCategory
from app.domain.entities.category import Category
from app.domain.entities.user import User
from app.presentation.api.dependencies.auth import get_current_user, require_admin
from app.presentation.api.dependencies.use_cases import (
    get_create_category,
    get_delete_category,
    get_get_category,
    get_list_categories,
    get_update_category,
)
from app.presentation.api.openapi import error_responses
from app.presentation.api.routing import AppRoute
from app.presentation.schemas.categories import (
    CategoryCreateRequest,
    CategoryResponse,
    CategoryUpdateRequest,
)

router = APIRouter(prefix="/categories", tags=["categories"], route_class=AppRoute)

CategoryId = Annotated[int, Path(gt=0)]


def _response(category: Category) -> CategoryResponse:
    return CategoryResponse(
        id=category.id,
        name=category.name.value,
        type=category.type,
        description=category.description,
        is_active=category.is_active,
    )


@router.get(
    "",
    summary="Listar categorías",
    response_model=list[CategoryResponse],
    status_code=200,
    responses=error_responses(401),
)
def list_categories(
    user: User = Depends(get_current_user),
    use_case: ListCategories = Depends(get_list_categories),
) -> list[CategoryResponse]:
    return [_response(c) for c in use_case.execute()]


@router.get(
    "/{category_id}",
    summary="Consultar una categoría",
    response_model=CategoryResponse,
    status_code=200,
    responses=error_responses(401, 404),
)
def get_category(
    category_id: CategoryId,
    user: User = Depends(get_current_user),
    use_case: GetCategory = Depends(get_get_category),
) -> CategoryResponse:
    return _response(use_case.execute(category_id))


@router.post(
    "",
    summary="Crear una categoría",
    response_model=CategoryResponse,
    status_code=201,
    responses=error_responses(400, 401, 403, 409, 422),
)
def create(
    body: CategoryCreateRequest,
    admin: User = Depends(require_admin),
    use_case: CreateCategory = Depends(get_create_category),
) -> CategoryResponse:
    command = CategoryCommand(
        name=body.name, type=body.type, description=body.description
    )
    return _response(use_case.execute(command))


@router.put(
    "/{category_id}",
    summary="Modificar una categoría",
    response_model=CategoryResponse,
    status_code=200,
    responses=error_responses(400, 401, 403, 404, 409, 422),
)
def update(
    category_id: CategoryId,
    body: CategoryUpdateRequest,
    admin: User = Depends(require_admin),
    use_case: UpdateCategory = Depends(get_update_category),
) -> CategoryResponse:
    command = CategoryCommand(
        name=body.name,
        type=body.type,
        description=body.description,
        is_active=body.is_active,
    )
    return _response(use_case.execute(category_id, command))


@router.delete(
    "/{category_id}",
    summary="Eliminar una categoría",
    status_code=204,
    responses=error_responses(401, 403, 404, 409),
)
def delete(
    category_id: CategoryId,
    admin: User = Depends(require_admin),
    use_case: DeleteCategory = Depends(get_delete_category),
) -> None:
    use_case.execute(category_id)
