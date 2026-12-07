from unittest.mock import MagicMock

from sqlalchemy import create_engine

from app.db.startup_lock import POSTGRESQL_STARTUP_LOCK_ID, database_startup_lock


def test_postgresql_startup_lock_holds_an_advisory_transaction_lock():
    engine = MagicMock()
    engine.dialect.name = "postgresql"
    connection = MagicMock()
    engine.connect.return_value.__enter__.return_value = connection

    with database_startup_lock(engine):
        connection.execute.assert_called_once()
        statement, parameters = connection.execute.call_args.args
        assert "pg_advisory_xact_lock" in str(statement)
        assert parameters == {"lock_id": POSTGRESQL_STARTUP_LOCK_ID}
        connection.begin.return_value.__enter__.assert_called_once()

    connection.begin.return_value.__exit__.assert_called_once()


def test_non_postgresql_startup_lock_is_a_noop():
    engine = create_engine("sqlite:///:memory:")

    with database_startup_lock(engine):
        pass

    engine.dispose()
