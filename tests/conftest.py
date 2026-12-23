import pytest
from werkzeug.security import generate_password_hash

from business import create_app
from business.models import Admin, db


@pytest.fixture
def app(tmp_path):
    a = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "test.sqlite"),
            "UPLOAD_DIR": tmp_path / "photos",
            "RATELIMIT_ENABLED": False,
            "WTF_CSRF_ENABLED": False,
            "BASE_URL": "https://example.org",
            "DEMO": True,
        }
    )
    runner = a.test_cli_runner()
    for cmd in ("upgrade", "upgrade", "seed"):
        result = runner.invoke(args=[cmd])
        assert result.exit_code == 0, result.exception
    with a.app_context():
        db.session.add(
            Admin(
                id=1,
                password=generate_password_hash("fictional-test", method="pbkdf2:sha256:1000"),
                token="test",
            )
        )
        db.session.commit()
    yield a
    with a.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def staff(client):
    assert client.post("/admin/login", data={"password": "fictional-test"}).status_code == 302
    return client
