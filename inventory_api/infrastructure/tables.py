"""Таблица stock_events в SQLAlchemy Core."""

from sqlalchemy import CheckConstraint, Column, Index, Integer, MetaData, String, Table

metadata = MetaData()

stock_events = Table(
    "stock_events",
    metadata,
    Column("id", String, primary_key=True),
    Column("sku", String, nullable=False),
    Column("warehouse", String, nullable=False),
    Column("qty", Integer, nullable=False),
    Column("operation_type", String, nullable=False),
    CheckConstraint("qty > 0", name="ck_stock_events_qty_positive"),
    CheckConstraint(
        "operation_type IN ('receipt', 'issue')",
        name="ck_stock_events_operation_type",
    ),
)

Index("ix_stock_events_warehouse_sku", stock_events.c.warehouse, stock_events.c.sku)
