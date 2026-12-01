"""Router de Transacciones (Req 26, 27, 28)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.application.dto import TransactionCommand
from app.application.use_cases.transactions.create_transaction import CreateTransaction
from app.application.use_cases.transactions.delete_transaction import DeleteTransaction
from app.application.use_cases.transactions.get_transaction import GetTransaction
from app.application.use_cases.transactions.list_transactions import ListTransactions
from app.application.use_cases.transactions.update_transaction import UpdateTransaction
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.repositories.transaction_repository import TransactionFilters
from app.domain.value_objects.enums import MovementType
from app.presentation.api.dependencies.auth import get_current_user
from app.presentation.api.dependencies.use_cases import (
    get_create_transaction,
    get_delete_transaction,
    get_get_transaction,
    get_list_transactions,
    get_update_transaction,
)
from app.presentation.api.openapi import error_responses
from app.presentation.api.routing import AppRoute
from app.presentation.schemas.transactions import TransactionRequest, TransactionResponse

router = APIRouter(prefix="/transactions", tags=["transactions"], route_class=AppRoute)

TxId = Annotated[int, Path(gt=0)]


def _response(tx: Transaction) -> TransactionResponse:
    return TransactionResponse(
        id=tx.id,
        type=tx.type,
        amount=tx.amount.amount,
        category_id=tx.category_id,
        transaction_date=tx.transaction_date,
        description=tx.description,
        created_at=tx.created_at,
    )


def _command(body: TransactionRequest) -> TransactionCommand:
    return TransactionCommand(
        type=body.type,
        amount=body.amount,
        category_id=body.category_id,
        transaction_date=body.transaction_date,
        description=body.description,
    )


@router.post(
    "",
    summary="Crear una transacción",
    response_model=TransactionResponse,
    status_code=201,
    responses=error_responses(400, 401, 422),
)
def create(
    body: TransactionRequest,
    user: User = Depends(get_current_user),
    use_case: CreateTransaction = Depends(get_create_transaction),
) -> TransactionResponse:
    return _response(use_case.execute(user, _command(body)))


@router.get(
    "",
    summary="Listar transacciones",
    response_model=list[TransactionResponse],
    status_code=200,
    responses=error_responses(400, 401, 422),
)
def list_transactions(
    user: User = Depends(get_current_user),
    use_case: ListTransactions = Depends(get_list_transactions),
    type: Annotated[MovementType | None, Query()] = None,
    category_id: Annotated[int | None, Query(gt=0)] = None,
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
) -> list[TransactionResponse]:
    filters = TransactionFilters(
        type=type, category_id=category_id, start_date=start_date, end_date=end_date
    )
    return [_response(tx) for tx in use_case.execute(user, filters)]


@router.get(
    "/{transaction_id}",
    summary="Consultar una transacción",
    response_model=TransactionResponse,
    status_code=200,
    responses=error_responses(401, 404),
)
def get_transaction(
    transaction_id: TxId,
    user: User = Depends(get_current_user),
    use_case: GetTransaction = Depends(get_get_transaction),
) -> TransactionResponse:
    return _response(use_case.execute(user, transaction_id))


@router.put(
    "/{transaction_id}",
    summary="Modificar una transacción",
    response_model=TransactionResponse,
    status_code=200,
    responses=error_responses(400, 401, 404, 422),
)
def update(
    transaction_id: TxId,
    body: TransactionRequest,
    user: User = Depends(get_current_user),
    use_case: UpdateTransaction = Depends(get_update_transaction),
) -> TransactionResponse:
    return _response(use_case.execute(user, transaction_id, _command(body)))


@router.delete(
    "/{transaction_id}",
    summary="Eliminar una transacción",
    status_code=204,
    responses=error_responses(401, 404),
)
def delete(
    transaction_id: TxId,
    user: User = Depends(get_current_user),
    use_case: DeleteTransaction = Depends(get_delete_transaction),
) -> None:
    use_case.execute(user, transaction_id)
