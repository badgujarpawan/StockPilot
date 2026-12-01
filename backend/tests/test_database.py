from app.database import normalize_database_url


def test_supabase_postgresql_url_uses_psycopg_driver():
    assert normalize_database_url("postgresql://user:pass@host/db") == (
        "postgresql+psycopg://user:pass@host/db"
    )


def test_legacy_postgres_url_uses_psycopg_driver():
    assert normalize_database_url("postgres://user:pass@host/db") == (
        "postgresql+psycopg://user:pass@host/db"
    )


def test_sqlite_url_remains_unchanged():
    assert normalize_database_url("sqlite:///local.db") == "sqlite:///local.db"
