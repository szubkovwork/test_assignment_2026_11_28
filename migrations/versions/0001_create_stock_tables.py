"""Таблицы stock_events и stock_agg."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "stock_events",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("sku", sa.String(), nullable=False),
        sa.Column("warehouse", sa.String(), nullable=False),
        sa.Column("qty", sa.Integer(), nullable=False),
        sa.Column("operation_type", sa.String(), nullable=False),
        sa.CheckConstraint("qty > 0", name="ck_stock_events_qty_positive"),
        sa.CheckConstraint(
            "operation_type IN ('receipt', 'issue')",
            name="ck_stock_events_operation_type",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_stock_events_warehouse_sku",
        "stock_events",
        ["warehouse", "sku"],
    )
    op.create_table(
        "stock_agg",
        sa.Column("sku", sa.String(), nullable=False),
        sa.Column("warehouse", sa.String(), nullable=False),
        sa.Column("qty", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("sku", "warehouse", name="pk_stock_agg"),
    )


def downgrade() -> None:
    op.drop_table("stock_agg")
    op.drop_index("ix_stock_events_warehouse_sku", table_name="stock_events")
    op.drop_table("stock_events")
