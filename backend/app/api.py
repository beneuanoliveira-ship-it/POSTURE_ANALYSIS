"""HTTP API for consent-controlled sharing.

Authentication is OIDC JWT only. The user UUID is resolved server-side from
(issuer, subject); actor identifiers are never accepted from request payloads.
"""
import os
from datetime import datetime
from uuid import UUID

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.consent import (
    ConsentWorkflowDenied, ConsentWorkflowExpired, accept_sharing_invitation,
    confirm_student_authorization, create_sharing_invitation,
    revoke_student_authorization,
)
from app.models import (
    SharingScope, User, StudentIdentityAccess, RecordStatus,
)

DATABASE_URL = os.environ.get("DATABASE_URL")
OIDC_ISSUER = os.environ.get("OIDC_ISSUER")
OIDC_AUDIENCE = os.environ.get("OIDC_AUDIENCE")
OIDC_JWKS_URL = os.environ.get("OIDC_JWKS_URL")
if not all([DATABASE_URL, OIDC_ISSUER, OIDC_AUDIENCE, OIDC_JWKS_URL]):
    # Import remains possible for static checks; readiness reports unavailable.
    Engine = None
    SessionLocal = None
else:
    Engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=Engine, expire_on_commit=False)

app = FastAPI(title="POSTURE_ANALYSIS API", version="0.1.0")
bearer = HTTPBearer(auto_error=False)
_jwks = jwt.PyJWKClient(OIDC_JWKS_URL) if OIDC_JWKS_URL else None


class Principal(BaseModel):
    user_id: UUID


class InvitationInput(BaseModel):
    student_id: UUID
    source_organization_id: UUID
    recipient_organization_id: UUID
    purpose: str = Field(min_length=3, max_length=1000)
    data_categories: list[str] = Field(min_length=1, max_length=5)
    scope: SharingScope
    consent_text_version: str = Field(min_length=1, max_length=40)
    expires_at: datetime

    class Config:
        extra = "forbid"


def get_session():
    if SessionLocal is None:
        raise HTTPException(status_code=503, detail="API database/OIDC configuration is incomplete")
    with SessionLocal() as session:
        yield session


def get_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: Session = Depends(get_session),
) -> Principal:
    if credentials is None or _jwks is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token required")
    try:
        signing_key = _jwks.get_signing_key_from_jwt(credentials.credentials).key
        claims = jwt.decode(
            credentials.credentials, signing_key,
            algorithms=["RS256", "ES256"],
            audience=OIDC_AUDIENCE, issuer=OIDC_ISSUER,
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
        )
        subject = claims["sub"]
        issuer = claims["iss"]
        user = session.scalar(select(User).where(
            User.identity_provider == issuer,
            User.provider_subject == subject,
        ))
        if user is None:
            raise HTTPException(status_code=403, detail="Authenticated identity is not provisioned")
        return Principal(user_id=user.id)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired access token")


@app.get("/health")
def health():
    """Liveness endpoint; does not imply database connectivity."""
    return {"status": "alive", "version": "0.1.0"}


@app.get("/ready")
def readiness():
    """Readiness endpoint that verifies configuration and database connectivity."""
    if SessionLocal is None or _jwks is None:
        raise HTTPException(status_code=503, detail="API database/OIDC configuration is incomplete")
    try:
        with SessionLocal() as session:
            session.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Database is unavailable")
    return {"status": "ready", "version": "0.1.0"}


@app.post("/v1/sharing/invitations", status_code=201)
def invite(
    payload: InvitationInput,
    principal: Principal = Depends(get_principal),
    session: Session = Depends(get_session),
):
    try:
        grant = create_sharing_invitation(
            session, actor_user_id=principal.user_id,
            student_id=payload.student_id,
            source_organization_id=payload.source_organization_id,
            recipient_organization_id=payload.recipient_organization_id,
            purpose=payload.purpose, data_categories=payload.data_categories,
            scope=payload.scope, consent_text_version=payload.consent_text_version,
            expires_at=payload.expires_at,
        )
        session.commit()
        return {"authorization_id": str(grant.id), "status": grant.status.value}
    except ConsentWorkflowDenied as exc:
        session.rollback()
        raise HTTPException(status_code=403, detail=str(exc))
    except Exception:
        session.rollback()
        raise


@app.post("/v1/sharing/{authorization_id}/confirm")
def confirm(
    authorization_id: UUID,
    principal: Principal = Depends(get_principal),
    session: Session = Depends(get_session),
):
    try:
        grant = confirm_student_authorization(
            session, authorization_id=authorization_id, actor_user_id=principal.user_id
        )
        session.commit()
        return {"authorization_id": str(grant.id), "status": grant.status.value}
    except ConsentWorkflowExpired as exc:
        session.commit()
        raise HTTPException(status_code=410, detail=str(exc))
    except ConsentWorkflowDenied as exc:
        session.rollback()
        raise HTTPException(status_code=403, detail=str(exc))


@app.post("/v1/sharing/{authorization_id}/accept")
def accept(
    authorization_id: UUID,
    principal: Principal = Depends(get_principal),
    session: Session = Depends(get_session),
):
    try:
        grant = accept_sharing_invitation(
            session, authorization_id=authorization_id, actor_user_id=principal.user_id
        )
        session.commit()
        return {"authorization_id": str(grant.id), "status": grant.status.value}
    except ConsentWorkflowExpired as exc:
        session.commit()
        raise HTTPException(status_code=410, detail=str(exc))
    except ConsentWorkflowDenied as exc:
        session.rollback()
        raise HTTPException(status_code=403, detail=str(exc))


@app.post("/v1/sharing/{authorization_id}/revoke")
def revoke(
    authorization_id: UUID,
    principal: Principal = Depends(get_principal),
    session: Session = Depends(get_session),
):
    try:
        grant = revoke_student_authorization(
            session, authorization_id=authorization_id, actor_user_id=principal.user_id
        )
        session.commit()
        return {"authorization_id": str(grant.id), "status": grant.status.value}
    except ConsentWorkflowDenied as exc:
        session.rollback()
        raise HTTPException(status_code=403, detail=str(exc))


@app.get("/v1/shared-history/{assessment_id}")
def shared_history(
    assessment_id: UUID,
    recipient_organization_id: UUID,
    principal: Principal = Depends(get_principal),
    session: Session = Depends(get_session),
):
    try:
        # Trusted actor context is set transaction-locally after OIDC validation.
        session.execute(text("SELECT set_config('app.user_id', :uid, true)"),
                        {"uid": str(principal.user_id)})
        rows = session.execute(text("""
            SELECT * FROM public.posture_shared_assessment_history(:aid, :recipient)
        """), {"aid": str(assessment_id), "recipient": str(recipient_organization_id)}).mappings().all()
        session.commit()  # commits audit event atomically with the read
        return {"items": [dict(row) for row in rows]}
    except Exception:
        session.rollback()
        raise HTTPException(status_code=403, detail="Shared history access denied")
