"""Pruebas de los Casos_de_Uso de autenticación con dobles (tarea 7.3).

Los dobles se crean con ``unittest.mock.create_autospec(..., instance=True)``
sobre los ``Protocol`` de los puertos y del Repositorio de Usuarios, de modo
que un método inexistente o una firma incorrecta hacen fallar la prueba
(Req 46.1). Cada prueba verifica el número de llamadas y los argumentos de
los dobles (Req 46.5).
"""

from dataclasses import replace
from datetime import datetime, timezone
from unittest.mock import create_autospec

import pytest

from app.application.dto import LoginCommand, RegisterUserCommand, TokenResult
from app.application.exceptions import (
    AuthenticationError,
    AuthFailure,
    ConflictError,
    TokenError,
)
from app.application.ports import PasswordHasher, TokenService, UnitOfWork
from app.application.use_cases.auth.authenticate_token import AuthenticateToken
from app.application.use_cases.auth.change_user_status import ChangeUserStatus
from app.application.use_cases.auth.create_initial_admin import CreateInitialAdmin
from app.application.use_cases.auth.login_user import LoginUser
from app.application.use_cases.auth.register_user import RegisterUser
from app.domain.entities.user import User
from app.domain.exceptions.errors import DomainError
from app.domain.repositories.user_repository import UserRepository
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import Role

PASSWORD = "contrasena-segura"
STORED_HASH = "$argon2id$v=19$hash-almacenado"
DUMMY_HASH = "$argon2id$v=19$hash-ficticio"


def make_user(
    user_id: int = 1,
    email: str = "ana@example.com",
    role: Role = Role.USER,
    is_active: bool = True,
) -> User:
    """Construye un Usuario persistido para alimentar los dobles."""
    return User(
        id=user_id,
        name="Ana",
        email=Email.create(email),
        password_hash=STORED_HASH,
        role=role,
        is_active=is_active,
        created_at=None,
    )


def make_users() -> UserRepository:
    return create_autospec(UserRepository, instance=True)


def make_hasher() -> PasswordHasher:
    return create_autospec(PasswordHasher, instance=True)


def make_tokens() -> TokenService:
    return create_autospec(TokenService, instance=True)


def make_uow() -> UnitOfWork:
    return create_autospec(UnitOfWork, instance=True)


# --- RegisterUser (Req 18.3, 18.7, 3.2) ---


def test_register_valid_user_adds_one_user_with_role_user_and_hashed_password_then_commits_once():
    # Arrange
    users, hasher, uow = make_users(), make_hasher(), make_uow()
    users.get_by_email.return_value = None
    hasher.hash.return_value = STORED_HASH
    users.add.side_effect = lambda user: replace(
        user, id=7, created_at=datetime.now(timezone.utc)
    )
    use_case = RegisterUser(users, hasher, uow)
    cmd = RegisterUserCommand(name="  Ana  ", email=" Ana@Example.COM ", password=PASSWORD)

    # Act
    created = use_case.execute(cmd)

    # Assert
    users.get_by_email.assert_called_once_with(Email("ana@example.com"))
    hasher.hash.assert_called_once_with(PASSWORD)
    users.add.assert_called_once()
    (added,), kwargs = users.add.call_args
    assert kwargs == {}
    assert added.role is Role.USER
    assert added.password_hash == STORED_HASH
    assert added.password_hash != PASSWORD
    assert added.email == Email("ana@example.com")
    assert added.name == "Ana"
    assert added.is_active is True
    assert added.id is None
    uow.commit.assert_called_once_with()
    uow.flush.assert_not_called()
    assert created.id == 7


def test_register_duplicate_email_raises_conflict_without_hash_add_or_commit():
    # Arrange
    users, hasher, uow = make_users(), make_hasher(), make_uow()
    users.get_by_email.return_value = make_user(email="ana@example.com")
    use_case = RegisterUser(users, hasher, uow)
    cmd = RegisterUserCommand(name="Otra Ana", email="ANA@example.com", password=PASSWORD)

    # Act
    with pytest.raises(ConflictError):
        use_case.execute(cmd)

    # Assert
    users.get_by_email.assert_called_once_with(Email("ana@example.com"))
    hasher.hash.assert_not_called()
    users.add.assert_not_called()
    uow.commit.assert_not_called()


# --- LoginUser (Req 20.4, 20.5, 4.6, 4.7, DT12) ---


def test_login_unknown_email_and_wrong_password_give_same_invalid_credentials_error():
    # Arrange
    unknown_users, unknown_hasher = make_users(), make_hasher()
    unknown_users.get_by_email.return_value = None
    unknown_hasher.verify.return_value = False
    unknown_tokens = make_tokens()
    known_users, known_hasher = make_users(), make_hasher()
    known_users.get_by_email.return_value = make_user()
    known_hasher.verify.return_value = False
    known_tokens = make_tokens()
    unknown_login = LoginUser(unknown_users, unknown_hasher, unknown_tokens, DUMMY_HASH)
    known_login = LoginUser(known_users, known_hasher, known_tokens, DUMMY_HASH)

    # Act
    with pytest.raises(AuthenticationError) as unknown_exc:
        unknown_login.execute(LoginCommand(email="nadie@example.com", password=PASSWORD))
    with pytest.raises(AuthenticationError) as wrong_exc:
        known_login.execute(LoginCommand(email="ana@example.com", password="otra-clave"))

    # Assert
    assert unknown_exc.value.failure is AuthFailure.INVALID_CREDENTIALS
    assert wrong_exc.value.failure is AuthFailure.INVALID_CREDENTIALS
    assert unknown_exc.value.message == wrong_exc.value.message
    unknown_users.get_by_email.assert_called_once_with(Email("nadie@example.com"))
    unknown_hasher.verify.assert_called_once_with(PASSWORD, DUMMY_HASH)
    known_users.get_by_email.assert_called_once_with(Email("ana@example.com"))
    known_hasher.verify.assert_called_once_with("otra-clave", STORED_HASH)
    unknown_tokens.issue.assert_not_called()
    known_tokens.issue.assert_not_called()


def test_login_invalid_email_format_verifies_against_dummy_hash_without_querying():
    # Arrange
    users, hasher, tokens = make_users(), make_hasher(), make_tokens()
    hasher.verify.return_value = False
    use_case = LoginUser(users, hasher, tokens, DUMMY_HASH)

    # Act
    with pytest.raises(AuthenticationError) as exc:
        use_case.execute(LoginCommand(email="sin-arroba", password=PASSWORD))

    # Assert
    assert exc.value.failure is AuthFailure.INVALID_CREDENTIALS
    users.get_by_email.assert_not_called()
    hasher.verify.assert_called_once_with(PASSWORD, DUMMY_HASH)
    tokens.issue.assert_not_called()


def test_login_inactive_user_with_wrong_password_gives_invalid_credentials():
    # Arrange
    users, hasher, tokens = make_users(), make_hasher(), make_tokens()
    users.get_by_email.return_value = make_user(is_active=False)
    hasher.verify.return_value = False
    use_case = LoginUser(users, hasher, tokens, DUMMY_HASH)

    # Act
    with pytest.raises(AuthenticationError) as exc:
        use_case.execute(LoginCommand(email="ana@example.com", password="otra-clave"))

    # Assert
    assert exc.value.failure is AuthFailure.INVALID_CREDENTIALS
    users.get_by_email.assert_called_once_with(Email("ana@example.com"))
    hasher.verify.assert_called_once_with("otra-clave", STORED_HASH)
    tokens.issue.assert_not_called()


def test_login_inactive_user_with_correct_password_gives_inactive_user_without_issuing_token():
    # Arrange
    users, hasher, tokens = make_users(), make_hasher(), make_tokens()
    users.get_by_email.return_value = make_user(is_active=False)
    hasher.verify.return_value = True
    use_case = LoginUser(users, hasher, tokens, DUMMY_HASH)

    # Act
    with pytest.raises(AuthenticationError) as exc:
        use_case.execute(LoginCommand(email="ana@example.com", password=PASSWORD))

    # Assert
    assert exc.value.failure is AuthFailure.INACTIVE_USER
    users.get_by_email.assert_called_once_with(Email("ana@example.com"))
    hasher.verify.assert_called_once_with(PASSWORD, STORED_HASH)
    tokens.issue.assert_not_called()


def test_login_active_user_with_correct_password_issues_token_for_its_id():
    # Arrange
    users, hasher, tokens = make_users(), make_hasher(), make_tokens()
    users.get_by_email.return_value = make_user(user_id=5)
    hasher.verify.return_value = True
    tokens.issue.return_value = "token-firmado"
    use_case = LoginUser(users, hasher, tokens, DUMMY_HASH)

    # Act
    result = use_case.execute(LoginCommand(email="ANA@example.com", password=PASSWORD))

    # Assert
    assert result == TokenResult(access_token="token-firmado", token_type="bearer")
    users.get_by_email.assert_called_once_with(Email("ana@example.com"))
    hasher.verify.assert_called_once_with(PASSWORD, STORED_HASH)
    tokens.issue.assert_called_once_with(5)


# --- AuthenticateToken (Req 21.6) ---


def test_authenticate_token_of_unknown_user_raises_invalid_token():
    # Arrange
    users, tokens = make_users(), make_tokens()
    tokens.decode.return_value = 99
    users.get_by_id.return_value = None
    use_case = AuthenticateToken(users, tokens)

    # Act
    with pytest.raises(TokenError) as exc:
        use_case.execute("token-de-usuario-borrado")

    # Assert
    assert exc.value.failure is AuthFailure.INVALID_TOKEN
    tokens.decode.assert_called_once_with("token-de-usuario-borrado")
    users.get_by_id.assert_called_once_with(99)
    tokens.issue.assert_not_called()


# --- ChangeUserStatus (Req 4.3) ---


def test_admin_deactivating_own_account_raises_domain_error_without_update_or_commit():
    # Arrange
    users, uow = make_users(), make_uow()
    admin = make_user(user_id=3, email="admin@example.com", role=Role.ADMIN)
    users.get_by_id.return_value = admin
    use_case = ChangeUserStatus(users, uow)

    # Act
    with pytest.raises(DomainError):
        use_case.execute(admin, 3, False)

    # Assert
    users.get_by_id.assert_called_once_with(3)
    users.update.assert_not_called()
    uow.commit.assert_not_called()
    assert admin.is_active is True


# --- CreateInitialAdmin (Req 25.5) ---


def test_initial_admin_with_existing_email_keeps_user_without_hash_add_or_commit():
    # Arrange
    users, hasher, uow = make_users(), make_hasher(), make_uow()
    existing = make_user(email="admin@example.com", role=Role.USER, is_active=False)
    users.get_by_email.return_value = existing
    use_case = CreateInitialAdmin(users, hasher, uow)

    # Act
    created = use_case.execute("Administrador", " ADMIN@example.com ", PASSWORD)

    # Assert
    assert created is False
    users.get_by_email.assert_called_once_with(Email("admin@example.com"))
    hasher.hash.assert_not_called()
    users.add.assert_not_called()
    uow.commit.assert_not_called()
    assert existing.role is Role.USER
    assert existing.is_active is False
