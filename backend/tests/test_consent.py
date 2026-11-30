from datetime import datetime, timedelta, timezone

import pytest

from app.consent import (
    ConsentWorkflowDenied,
    ConsentWorkflowExpired,
    accept_sharing_invitation,
    confirm_student_authorization,
    create_sharing_invitation,
    revoke_student_authorization,
)
from app.models import (
    AuditEvent, MembershipRole, OrganizationMembership, RecordStatus,
    SharingScope, SharingStatus, StudentIdentityAccess, StudentAuthorityType, User,
)


def setup_invitation(db):
    from tests.test_sharing import seed
    user, recipient_org, assessment, _ = seed(db, status=SharingStatus.REVOKED)
    origin_member = db.query(OrganizationMembership).filter_by(
        organization_id=assessment.organization_id
    ).one()
    recipient_member = db.query(OrganizationMembership).filter_by(
        organization_id=recipient_org.id
    ).one()
    recipient_member.role = MembershipRole.ADMIN
    db.flush()
    expires = datetime.now(timezone.utc) + timedelta(days=30)
    grant = create_sharing_invitation(
        db,
        actor_user_id=origin_member.user_id,
        student_id=assessment.student_id,
        source_organization_id=assessment.organization_id,
        recipient_organization_id=recipient_org.id,
        purpose="Acompanhamento solicitado pelo aluno",
        data_categories=["BODY_COMPOSITION"],
        scope=SharingScope.READ_DETAILED,
        consent_text_version="consent-v1",
        expires_at=expires,
    )
    identity_user = User(
        identity_provider="test", provider_subject="student"
    )
    db.add(identity_user)
    db.flush()
    identity = StudentIdentityAccess(
        student_id=assessment.student_id,
        user_id=identity_user.id,
        authority_type=StudentAuthorityType.STUDENT,
        status=RecordStatus.ACTIVE,
        verified_at=datetime.now(timezone.utc),
        evidence_reference="private://identity/student-verification",
    )
    db.add(identity)
    db.flush()
    return grant, identity_user, recipient_member


def test_consent_requires_student_confirmation_then_recipient_acceptance(db):
    grant, student_user, recipient_member = setup_invitation(db)
    assert grant.status == SharingStatus.PENDING_STUDENT

    confirm_student_authorization(
        db, authorization_id=grant.id, actor_user_id=student_user.id
    )
    assert grant.status == SharingStatus.PENDING_RECIPIENT
    assert grant.authorized_by_user_id == student_user.id
    assert grant.evidence_reference == "private://identity/student-verification"

    accept_sharing_invitation(
        db, authorization_id=grant.id, actor_user_id=recipient_member.user_id
    )
    assert grant.status == SharingStatus.ACTIVE
    assert grant.accepted_by_user_id == recipient_member.user_id
    assert db.query(AuditEvent).filter_by(resource_id=grant.id).count() == 3


def test_unverified_person_cannot_confirm_consent(db):
    grant, student_user, _ = setup_invitation(db)
    identity = db.query(StudentIdentityAccess).filter_by(user_id=student_user.id).one()
    identity.verified_at = None
    db.flush()
    with pytest.raises(ConsentWorkflowDenied):
        confirm_student_authorization(
            db, authorization_id=grant.id, actor_user_id=student_user.id
        )


def test_recipient_professional_cannot_accept_invitation(db):
    grant, student_user, recipient_member = setup_invitation(db)
    confirm_student_authorization(
        db, authorization_id=grant.id, actor_user_id=student_user.id
    )
    recipient_member.role = MembershipRole.PROFESSIONAL
    db.flush()
    with pytest.raises(ConsentWorkflowDenied):
        accept_sharing_invitation(
            db, authorization_id=grant.id, actor_user_id=recipient_member.user_id
        )


def test_student_can_revoke_active_authorization(db):
    grant, student_user, recipient_member = setup_invitation(db)
    confirm_student_authorization(
        db, authorization_id=grant.id, actor_user_id=student_user.id
    )
    accept_sharing_invitation(
        db, authorization_id=grant.id, actor_user_id=recipient_member.user_id
    )
    revoke_student_authorization(
        db, authorization_id=grant.id, actor_user_id=student_user.id
    )
    assert grant.status == SharingStatus.REVOKED
    assert grant.revoked_at is not None


def test_other_user_cannot_revoke_authorization(db):
    grant, student_user, recipient_member = setup_invitation(db)
    confirm_student_authorization(
        db, authorization_id=grant.id, actor_user_id=student_user.id
    )
    accept_sharing_invitation(
        db, authorization_id=grant.id, actor_user_id=recipient_member.user_id
    )
    with pytest.raises(ConsentWorkflowDenied):
        revoke_student_authorization(
            db, authorization_id=grant.id, actor_user_id=recipient_member.user_id
        )


def test_expired_student_confirmation_is_persisted_and_audited(db):
    grant, student_user, _ = setup_invitation(db)
    now = datetime.now(timezone.utc)
    grant.expires_at = now - timedelta(seconds=1)
    db.flush()
    with pytest.raises(ConsentWorkflowExpired):
        confirm_student_authorization(
            db, authorization_id=grant.id, actor_user_id=student_user.id, now=now
        )
    assert grant.status == SharingStatus.EXPIRED
    assert db.query(AuditEvent).filter_by(
        resource_id=grant.id, action="SHARING_INVITATION_EXPIRED"
    ).count() == 1


def test_expired_recipient_acceptance_is_persisted_and_audited(db):
    grant, student_user, recipient_member = setup_invitation(db)
    confirm_student_authorization(
        db, authorization_id=grant.id, actor_user_id=student_user.id
    )
    now = datetime.now(timezone.utc)
    grant.expires_at = now - timedelta(seconds=1)
    db.flush()
    with pytest.raises(ConsentWorkflowExpired):
        accept_sharing_invitation(
            db, authorization_id=grant.id, actor_user_id=recipient_member.user_id, now=now
        )
    assert grant.status == SharingStatus.EXPIRED
    assert db.query(AuditEvent).filter_by(
        resource_id=grant.id, action="SHARING_INVITATION_EXPIRED"
    ).count() == 1
