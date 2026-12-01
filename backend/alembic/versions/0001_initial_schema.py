"""Esquema inicial de Budgetly (Req 43.3).

Crea las cuatro tablas ``users``, ``categories``, ``transactions`` y
``budgets`` con las mismas columnas, claves foráneas ``ON DELETE RESTRICT``,
restricciones e índices que los modelos ORM (sección *Data Models* de
``design.md``). Los ``CHECK`` usan los nombres cortos de los modelos (por
ejemplo ``amount_positive``); Alembic aplica la convención de
``target_metadata`` y produce ``ck_<tabla>_<nombre>``. ``downgrade`` elimina
las tablas en orden inverso para respetar las claves foráneas (Req 43.5).

Revision ID: 0001
Revises:
Create Date: 2025-01-01 00:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

from app.infrastructure.database.types import MoneyCents, UTCDateTime

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=5), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.CheckConstraint("role IN ('USER','ADMIN')", name="role_valid"),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )

    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("normalized_name", sa.String(length=50), nullable=False),
        sa.Column("type", sa.String(length=7), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.CheckConstraint("type IN ('INGRESO','GASTO')", name="type_valid"),
        sa.PrimaryKeyConstraint("id", name="pk_categories"),
        sa.UniqueConstraint("normalized_name", name="uq_categories_normalized_name"),
    )

    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(length=7), nullable=False),
        sa.Column("amount_cents", MoneyCents(), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.CheckConstraint("type IN ('INGRESO','GASTO')", name="type_valid"),
        sa.CheckConstraint("amount_cents > 0", name="amount_positive"),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            name="fk_transactions_category_id_categories",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
            name="fk_transactions_owner_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_transactions"),
    )
    op.create_index(
        "ix_transactions_category", "transactions", ["category_id"], unique=False
    )
    op.create_index(
        "ix_transactions_owner_date",
        "transactions",
        ["owner_id", "transaction_date"],
        unique=False,
    )

    op.create_table(
        "budgets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("limit_cents", MoneyCents(), nullable=False),
        sa.Column("month", sa.Integer(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.CheckConstraint("limit_cents > 0", name="limit_positive"),
        sa.CheckConstraint("month BETWEEN 1 AND 12", name="month_valid"),
        sa.CheckConstraint("year BETWEEN 2000 AND 2100", name="year_valid"),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            name="fk_budgets_category_id_categories",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
            name="fk_budgets_owner_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_budgets"),
        sa.UniqueConstraint(
            "owner_id",
            "category_id",
            "month",
            "year",
            name="uq_budget_owner_category_period",
        ),
    )
    op.create_index(
        "ix_budgets_owner_period",
        "budgets",
        ["owner_id", "year", "month"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_budgets_owner_period", table_name="budgets")
    op.drop_table("budgets")
    op.drop_index("ix_transactions_owner_date", table_name="transactions")
    op.drop_index("ix_transactions_category", table_name="transactions")
    op.drop_table("transactions")
    op.drop_table("categories")
    op.drop_table("users")
