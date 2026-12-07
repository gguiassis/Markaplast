from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import text
from sqlalchemy.engine import Engine


POSTGRESQL_STARTUP_LOCK_ID = 0x4D41524B41504C


@contextmanager
def database_startup_lock(engine: Engine) -> Iterator[None]:
    if engine.dialect.name != "postgresql":
        yield
        return

    with engine.connect() as connection:
        with connection.begin():
            connection.execute(
                text("SELECT pg_advisory_xact_lock(CAST(:lock_id AS BIGINT))"),
                {"lock_id": POSTGRESQL_STARTUP_LOCK_ID},
            )
            yield
