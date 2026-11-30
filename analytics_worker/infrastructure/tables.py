"""Таблица stock_agg в SQLAlchemy Core."""

from sqlalchemy import Column, Integer, MetaData, PrimaryKeyConstraint, String, Table

metadata = MetaData()

stock_agg = Table(
    "stock_agg",
    metadata,
    Column("sku", String, nullable=False),
    Column("warehouse", String, nullable=False),
    Column("qty", Integer, nullable=False),
    PrimaryKeyConstraint("sku", "warehouse", name="pk_stock_agg"),
)
