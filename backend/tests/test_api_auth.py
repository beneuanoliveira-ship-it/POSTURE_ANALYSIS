from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import api
from app.models import Base


class FakeJwks:
    def get_signing_key_from_jwt(self, token):
        raise ValueError("invalid token")


def test_health_reports_missing_configuration(monkeypatch):
    monkeypatch.setattr(api, "SessionLocal", None)
    monkeypatch.setattr(api, "_jwks", None)
    response = TestClient(api.app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "not_configured"


def test_protected_endpoint_rejects_missing_bearer(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    def session_override():
        with Session(engine) as session:
            yield session

    monkeypatch.setattr(api, "SessionLocal", object())
    monkeypatch.setattr(api, "_jwks", FakeJwks())
    api.app.dependency_overrides[api.get_session] = session_override
    try:
        response = TestClient(api.app).get(
            f"/v1/shared-history/{uuid4()}?recipient_organization_id={uuid4()}"
        )
        assert response.status_code == 401
    finally:
        api.app.dependency_overrides.clear()
        engine.dispose()


def test_protected_endpoint_rejects_invalid_token(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    def session_override():
        with Session(engine) as session:
            yield session

    monkeypatch.setattr(api, "SessionLocal", object())
    monkeypatch.setattr(api, "_jwks", FakeJwks())
    api.app.dependency_overrides[api.get_session] = session_override
    try:
        response = TestClient(api.app).get(
            f"/v1/shared-history/{uuid4()}?recipient_organization_id={uuid4()}",
            headers={"Authorization": "Bearer not-a-real-token"},
        )
        assert response.status_code == 401
    finally:
        api.app.dependency_overrides.clear()
        engine.dispose()
