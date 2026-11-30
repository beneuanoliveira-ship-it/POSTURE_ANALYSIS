from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pydantic import ValidationError
import pytest

from app import api
from app.models import Base


class FakeJwks:
    def get_signing_key_from_jwt(self, token):
        raise ValueError("invalid token")


def test_health_is_liveness_even_without_configuration(monkeypatch):
    monkeypatch.setattr(api, "SessionLocal", None)
    monkeypatch.setattr(api, "_jwks", None)
    response = TestClient(api.app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"
    readiness = TestClient(api.app).get("/ready")
    assert readiness.status_code == 503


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


def test_invitation_payload_rejects_client_supplied_actor_identity():
    payload = {
        "student_id": str(uuid4()),
        "source_organization_id": str(uuid4()),
        "recipient_organization_id": str(uuid4()),
        "purpose": "Continuity of assessment",
        "data_categories": ["POSTURAL"],
        "scope": "READ_SUMMARY",
        "consent_text_version": "v1",
        "expires_at": "2027-01-01T12:00:00Z",
        "actor_user_id": str(uuid4()),
    }
    with pytest.raises(ValidationError):
        api.InvitationInput.parse_obj(payload)


def test_readiness_returns_503_when_database_is_unavailable(monkeypatch):
    class BrokenSession:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, _statement):
            raise RuntimeError("database unavailable")

    monkeypatch.setattr(api, "SessionLocal", lambda: BrokenSession())
    monkeypatch.setattr(api, "_jwks", FakeJwks())
    response = TestClient(api.app).get("/ready")
    assert response.status_code == 503
