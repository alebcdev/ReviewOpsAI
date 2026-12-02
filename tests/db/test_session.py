from sqlalchemy.engine import URL

from backend.app.db.session import _build_database_url


def test_build_database_url_preserves_reserved_password_characters():
    password = "test@:/#%token"

    database_url = _build_database_url(
        username="test-user",
        password=password,
        host="postgres.example",
        port=5433,
        database="reviews-db",
    )

    assert isinstance(database_url, URL)
    assert database_url.drivername == "postgresql+psycopg"
    assert database_url.username == "test-user"
    assert database_url.password == password
    assert database_url.host == "postgres.example"
    assert database_url.port == 5433
    assert database_url.database == "reviews-db"
