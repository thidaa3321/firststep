"""SQLite helpers shared by the fake GDI and commune databases."""

import json
import os
import sys
from datetime import date, time
from pathlib import Path

from sqlalchemy import Date, MetaData, Time, create_engine, event, select
from sqlalchemy.engine import Engine


def make_engine(path: str | Path) -> Engine:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{path}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        # SQLite ignores foreign keys unless asked.
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


def _convert(column, value):
    if value is not None and isinstance(column.type, Date):
        return date.fromisoformat(value)
    if value is not None and isinstance(column.type, Time):
        return time.fromisoformat(value)
    return value


def load(engine: Engine, metadata: MetaData, seed_file: Path, reset: bool = False) -> bool:
    """Create the tables and fill them once. Returns False if data was already there."""
    data = json.loads(seed_file.read_text(encoding="utf-8"))
    unknown = set(data) - set(metadata.tables)
    if unknown:
        raise ValueError(f"seed file names unknown tables: {sorted(unknown)}")

    if reset:
        metadata.drop_all(engine)
    metadata.create_all(engine)

    with engine.begin() as connection:
        for table in metadata.sorted_tables:
            if connection.execute(select(table).limit(1)).first():
                return False
        # sorted_tables puts a table after the tables it refers to.
        for table in metadata.sorted_tables:
            for row in data.get(table.name, []):
                values = {key: _convert(table.c[key], value) for key, value in row.items()}
                connection.execute(table.insert().values(**values))
    return True


def run_seed(name: str, metadata: MetaData, seed_file: Path) -> None:
    path = os.getenv("DB_PATH", f".data/{name}.db")
    filled = load(make_engine(path), metadata, seed_file, reset="--reset" in sys.argv)
    print(f"{name}: {'loaded test data into' if filled else 'kept existing data in'} {path}")
