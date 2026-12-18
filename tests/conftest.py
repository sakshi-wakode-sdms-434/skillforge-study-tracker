import pytest

from app import create_app
from app.extensions import db
from app.security import reset_limits


@pytest.fixture()
def app():
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()
    reset_limits()


@pytest.fixture()
def client(app):
    return app.test_client()


def register(client, email="raj@example.com"):
    return client.post(
        "/auth/register",
        data={
            "name": "Raj More",
            "email": email,
            "mobile": "+919370819180",
            "password": "password123",
            "confirm": "password123",
        },
        follow_redirects=True,
    )
