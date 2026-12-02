"""Fábricas de Casos_de_Uso que los componen con sus dependencias (Req 40.4, 40.6)."""

from fastapi import Depends

from app.application.services.budget_evaluation_service import BudgetEvaluationService
from app.application.ports import Clock, PasswordHasher, TokenService, UnitOfWork
from app.application.use_cases.auth.authenticate_token import AuthenticateToken
from app.application.use_cases.auth.change_user_status import ChangeUserStatus
from app.application.use_cases.auth.get_user import GetUser
from app.application.use_cases.auth.list_users import ListUsers
from app.application.use_cases.auth.login_user import LoginUser
from app.application.use_cases.auth.change_password import ChangePassword
from app.application.use_cases.auth.register_user import RegisterUser
from app.application.use_cases.auth.update_profile import UpdateProfile
from app.application.use_cases.budgets.create_budget import CreateBudget
from app.application.use_cases.budgets.delete_budget import DeleteBudget
from app.application.use_cases.budgets.get_budget import GetBudget
from app.application.use_cases.budgets.list_budgets import ListBudgets
from app.application.use_cases.budgets.update_budget import UpdateBudget
from app.application.use_cases.categories.create_category import CreateCategory
from app.application.use_cases.categories.delete_category import DeleteCategory
from app.application.use_cases.categories.get_category import GetCategory
from app.application.use_cases.categories.list_categories import ListCategories
from app.application.use_cases.categories.update_category import UpdateCategory
from app.application.use_cases.dashboard.get_budget_status import GetBudgetStatus
from app.application.use_cases.dashboard.get_expenses_by_category import (
    GetExpensesByCategory,
)
from app.application.use_cases.dashboard.get_monthly_summary import GetMonthlySummary
from app.application.use_cases.dashboard.get_summary import GetSummary
from app.application.use_cases.transactions.create_transaction import CreateTransaction
from app.application.use_cases.transactions.delete_transaction import DeleteTransaction
from app.application.use_cases.transactions.get_transaction import GetTransaction
from app.application.use_cases.transactions.list_transactions import ListTransactions
from app.application.use_cases.transactions.update_transaction import UpdateTransaction
from app.presentation.api.dependencies.repositories import (
    get_budget_repository,
    get_category_repository,
    get_transaction_repository,
    get_user_repository,
)
from app.presentation.api.dependencies.services import (
    get_clock,
    get_dummy_password_hash,
    get_password_hasher,
    get_token_service,
    get_unit_of_work,
)


def _evaluator(transactions) -> BudgetEvaluationService:
    return BudgetEvaluationService(transactions)


# --- auth ---

def get_register_user(
    users=Depends(get_user_repository),
    hasher: PasswordHasher = Depends(get_password_hasher),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> RegisterUser:
    return RegisterUser(users, hasher, uow)


def get_login_user(
    users=Depends(get_user_repository),
    hasher: PasswordHasher = Depends(get_password_hasher),
    tokens: TokenService = Depends(get_token_service),
    dummy_hash: str = Depends(get_dummy_password_hash),
) -> LoginUser:
    return LoginUser(users, hasher, tokens, dummy_hash)


def get_authenticate_token(
    users=Depends(get_user_repository),
    tokens: TokenService = Depends(get_token_service),
) -> AuthenticateToken:
    return AuthenticateToken(users, tokens)


def get_list_users(users=Depends(get_user_repository)) -> ListUsers:
    return ListUsers(users)


def get_get_user(users=Depends(get_user_repository)) -> GetUser:
    return GetUser(users)


def get_change_user_status(
    users=Depends(get_user_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> ChangeUserStatus:
    return ChangeUserStatus(users, uow)


def get_update_profile(
    users=Depends(get_user_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> UpdateProfile:
    return UpdateProfile(users, uow)


def get_change_password(
    users=Depends(get_user_repository),
    hasher: PasswordHasher = Depends(get_password_hasher),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> ChangePassword:
    return ChangePassword(users, hasher, uow)


# --- transactions ---

def get_create_transaction(
    transactions=Depends(get_transaction_repository),
    categories=Depends(get_category_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> CreateTransaction:
    return CreateTransaction(transactions, categories, uow)


def get_list_transactions(
    transactions=Depends(get_transaction_repository),
) -> ListTransactions:
    return ListTransactions(transactions)


def get_get_transaction(
    transactions=Depends(get_transaction_repository),
) -> GetTransaction:
    return GetTransaction(transactions)


def get_update_transaction(
    transactions=Depends(get_transaction_repository),
    categories=Depends(get_category_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> UpdateTransaction:
    return UpdateTransaction(transactions, categories, uow)


def get_delete_transaction(
    transactions=Depends(get_transaction_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> DeleteTransaction:
    return DeleteTransaction(transactions, uow)


# --- budgets ---

def get_create_budget(
    budgets=Depends(get_budget_repository),
    categories=Depends(get_category_repository),
    transactions=Depends(get_transaction_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> CreateBudget:
    return CreateBudget(budgets, categories, _evaluator(transactions), uow)


def get_list_budgets(
    budgets=Depends(get_budget_repository),
    transactions=Depends(get_transaction_repository),
) -> ListBudgets:
    return ListBudgets(budgets, _evaluator(transactions))


def get_get_budget(
    budgets=Depends(get_budget_repository),
    transactions=Depends(get_transaction_repository),
) -> GetBudget:
    return GetBudget(budgets, _evaluator(transactions))


def get_update_budget(
    budgets=Depends(get_budget_repository),
    categories=Depends(get_category_repository),
    transactions=Depends(get_transaction_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> UpdateBudget:
    return UpdateBudget(budgets, categories, _evaluator(transactions), uow)


def get_delete_budget(
    budgets=Depends(get_budget_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> DeleteBudget:
    return DeleteBudget(budgets, uow)


# --- categories ---

def get_list_categories(
    categories=Depends(get_category_repository),
) -> ListCategories:
    return ListCategories(categories)


def get_get_category(categories=Depends(get_category_repository)) -> GetCategory:
    return GetCategory(categories)


def get_create_category(
    categories=Depends(get_category_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> CreateCategory:
    return CreateCategory(categories, uow)


def get_update_category(
    categories=Depends(get_category_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> UpdateCategory:
    return UpdateCategory(categories, uow)


def get_delete_category(
    categories=Depends(get_category_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> DeleteCategory:
    return DeleteCategory(categories, uow)


# --- dashboard ---

def get_get_summary(
    transactions=Depends(get_transaction_repository),
    clock: Clock = Depends(get_clock),
) -> GetSummary:
    return GetSummary(transactions, clock)


def get_get_expenses_by_category(
    transactions=Depends(get_transaction_repository),
    categories=Depends(get_category_repository),
    clock: Clock = Depends(get_clock),
) -> GetExpensesByCategory:
    return GetExpensesByCategory(transactions, categories, clock)


def get_get_monthly_summary(
    transactions=Depends(get_transaction_repository),
    clock: Clock = Depends(get_clock),
) -> GetMonthlySummary:
    return GetMonthlySummary(transactions, clock)


def get_get_budget_status(
    budgets=Depends(get_budget_repository),
    categories=Depends(get_category_repository),
    transactions=Depends(get_transaction_repository),
    clock: Clock = Depends(get_clock),
) -> GetBudgetStatus:
    return GetBudgetStatus(budgets, categories, _evaluator(transactions), clock)
