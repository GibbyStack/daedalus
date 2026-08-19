from daedalus.cli.commands.build import _session_summary
from daedalus.cli.commands.session import _resolve_database_url
from daedalus.schema.app import DaedalusApp
from daedalus.schema.session import SessionConfig, SessionPersistence


class TestResolveDatabaseUrl:
    def test_postgresql_defaults_to_databse_url_env(self):
        assert _resolve_database_url(SessionPersistence.POSTGRESQL, None) == "$DATABASE_URL"

    def test_cloud_sql_defaults_to_databse_url_env(self):
        assert _resolve_database_url(SessionPersistence.CLOUD_SQL, None) == "$DATABASE_URL"

    def test_explicit_url_wins(self):
        assert (
            _resolve_database_url(SessionPersistence.POSTGRESQL, "$CUSTOM_URL")
            == "$CUSTOM_URL"
        )

    def test_sqlite_has_no_default(self):
        assert _resolve_database_url(SessionPersistence.SQLITE, None) is None

    def test_in_memory_has_no_default(self):
        assert _resolve_database_url(SessionPersistence.IN_MEMORY, None) is None


class TestSessionSummary:
    def _summary(self, session: SessionConfig) -> str:
        return _session_summary(DaedalusApp(name="test-app", session=session))

    def test_in_memory(self):
        assert self._summary(SessionConfig(persistence=SessionPersistence.IN_MEMORY)) == "in_memory"

    def test_sqlite(self):
        assert self._summary(SessionConfig(persistence=SessionPersistence.SQLITE)) == "sqlite"

    def test_postgresql_with_url(self):
        session = SessionConfig(
            persistence=SessionPersistence.POSTGRESQL,
            database_url="$DATABASE_URL",
        )
        assert self._summary(session) == "postgresql ($DATABASE_URL)"

    def test_cloud_sql_with_url(self):
        session = SessionConfig(
            persistence=SessionPersistence.CLOUD_SQL,
            database_url="$CLOUD_SQL_URL",
        )
        assert self._summary(session) == "cloud_sql ($CLOUD_SQL_URL)"

    def test_postgresql_without_url(self):
        session = SessionConfig(persistence=SessionPersistence.POSTGRESQL)
        assert self._summary(session) == "postgresql"
