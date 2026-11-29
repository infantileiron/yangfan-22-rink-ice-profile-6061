"""Initial schema for a fresh Compose volume, with idempotent incremental changes."""
from sqlalchemy import inspect, text

from src.models.account import Account
from src.models.audit import Event
from src.models.dataset import Dataset
from src.models.model_version import ModelVersion
from src.models.review import Review
from src.models.run import Run

SCHEMA = (Account, Dataset, Run, Review, Event, ModelVersion)


def migrate(engine):
    tables = [model.__table__ for model in SCHEMA]
    Account.metadata.create_all(engine, tables=tables)
    # 兼容保留命名卷的旧库：补齐后续版本新增的列与表。
    inspector = inspect(engine)
    run_columns = {column["name"] for column in inspector.get_columns("runs")}
    if "model_version" not in run_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE runs ADD COLUMN model_version VARCHAR(40) NULL"))
