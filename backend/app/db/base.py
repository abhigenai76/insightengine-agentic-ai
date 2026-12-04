"""SQLAlchemy declarative base for InsightEngine ORM models.

All ORM model classes must inherit from Base defined here so that
Alembic migrations and schema management have a single source of truth.

No business tables are defined in this phase; this file establishes
the base class only.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared declarative base.

    Future models:
        class SomeModel(Base):
            __tablename__ = "some_table"
            ...
    """
