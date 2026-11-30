from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import (
    Assessment, AssessmentModality, AssessmentStatus, AuditEvent, Base, MembershipRole,
    Organization, OrganizationMembership, RecordStatus, SharingScope,
    SharingStatus, Student, StudentDataSharingAuthorization,
    StudentOrganizationLink, User,
)
from app.sharing import SharedAccessDenied, require_shared_assessment_access


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def seed(db, *, expires_in_days=7, categories=None, scope=SharingScope.READ_DETAILED, status=SharingStatus.ACTIVE):
    user_origin = User(identity_provider="test", provider_subject="origin")
    user_recipient = User(identity_provider="test", provider_subject="recipient")
    org_origin = Organization(name="Academia A")
    org_recipient = Organization(name="Clínica B")
    student = Student(full_name="Pessoa de teste")
    db.add_all([user_origin, user_recipient, org_origin, org_recipient, student])
    db.flush()

    origin_member = OrganizationMembership(organization_id=org_origin.id, user_id=user_origin.id, role=MembershipRole.PROFESSIONAL, status=RecordStatus.ACTIVE)
    recipient_member = OrganizationMembership(organization_id=org_recipient.id, user_id=user_recipient.id, role=MembershipRole.READ_ONLY, status=RecordStatus.ACTIVE)
    db.add_all([origin_member, recipient_member])
    db.flush()

    db.add_all([
        StudentOrganizationLink(student_id=student.id, organization_id=org_origin.id, status=RecordStatus.ACTIVE),
        StudentOrganizationLink(student_id=student.id, organization_id=org_recipient.id, status=RecordStatus.ACTIVE),
    ])
    db.flush()

    assessment = Assessment(
        organization_id=org_origin.id,
        student_id=student.id,
        created_by_membership_id=origin_member.id,
        modality=AssessmentModality.BODY_COMPOSITION,
        status=AssessmentStatus.COMPLETED,
        protocol_name="Protocolo de teste",
        performed_at=datetime.now(timezone.utc),
    )
    db.add(assessment)
    db.flush()

    now = datetime.now(timezone.utc)
    grant = StudentDataSharingAuthorization(
        student_id=student.id,
        source_organization_id=org_origin.id,
        recipient_organization_id=org_recipient.id,
        status=status,
        purpose="Acompanhamento longitudinal solicitado pelo aluno",
        data_categories=categories or ["BODY_COMPOSITION"],
        scope=scope,
        authorized_by_user_id=user_origin.id,
        accepted_by_user_id=user_recipient.id,
        consent_text_version="v1",
        evidence_reference="private://consent/evidence-001",
        granted_at=now - timedelta(minutes=1),
        expires_at=now + timedelta(days=expires_in_days),
    )
    db.add(grant)
    db.flush()
    return user_recipient, org_recipient, assessment, grant


def test_active_grant_allows_read_only_assessment_access(db):
    user, org, assessment, _ = seed(db)
    result = require_shared_assessment_access(
        db, actor_user_id=user.id, recipient_organization_id=org.id,
        assessment_id=assessment.id, requested_category="BODY_COMPOSITION",
    )
    assert result.id == assessment.id
    event = db.query(AuditEvent).filter_by(action="SHARED_ASSESSMENT_READ").one()
    assert event.actor_user_id == user.id
    assert event.resource_id == assessment.id


def test_no_membership_denies_access(db):
    user, org, assessment, _ = seed(db)
    outsider = User(identity_provider="test", provider_subject="outsider")
    db.add(outsider)
    db.flush()
    with pytest.raises(SharedAccessDenied):
        require_shared_assessment_access(
            db, actor_user_id=outsider.id, recipient_organization_id=org.id,
            assessment_id=assessment.id, requested_category="BODY_COMPOSITION",
        )


def test_revoked_grant_denies_access(db):
    user, org, assessment, grant = seed(db, status=SharingStatus.REVOKED)
    with pytest.raises(SharedAccessDenied):
        require_shared_assessment_access(
            db, actor_user_id=user.id, recipient_organization_id=org.id,
            assessment_id=assessment.id, requested_category="BODY_COMPOSITION",
        )


def test_expired_grant_denies_access(db):
    user, org, assessment, grant = seed(db, expires_in_days=-1)
    with pytest.raises(SharedAccessDenied):
        require_shared_assessment_access(
            db, actor_user_id=user.id, recipient_organization_id=org.id,
            assessment_id=assessment.id, requested_category="BODY_COMPOSITION",
        )


def test_unapproved_category_denies_access(db):
    user, org, assessment, _ = seed(db, categories=["POSTURAL"])
    with pytest.raises(SharedAccessDenied):
        require_shared_assessment_access(
            db, actor_user_id=user.id, recipient_organization_id=org.id,
            assessment_id=assessment.id, requested_category="BODY_COMPOSITION",
        )


def test_summary_scope_does_not_allow_detailed_access(db):
    user, org, assessment, _ = seed(db, scope=SharingScope.READ_SUMMARY)
    with pytest.raises(SharedAccessDenied):
        require_shared_assessment_access(
            db, actor_user_id=user.id, recipient_organization_id=org.id,
            assessment_id=assessment.id, requested_category="BODY_COMPOSITION",
            require_detailed=True,
        )


def test_pending_authorization_denies_access(db):
    user, org, assessment, _ = seed(db, status=SharingStatus.PENDING_RECIPIENT)
    with pytest.raises(SharedAccessDenied):
        require_shared_assessment_access(
            db, actor_user_id=user.id, recipient_organization_id=org.id,
            assessment_id=assessment.id, requested_category="BODY_COMPOSITION",
        )



def test_inactive_recipient_student_link_denies_access(db):
    user, org, assessment, _ = seed(db)
    link = db.query(StudentOrganizationLink).filter_by(
        student_id=assessment.student_id, organization_id=org.id
    ).one()
    link.status = RecordStatus.REVOKED
    link.revoked_at = datetime.now(timezone.utc)
    db.flush()
    with pytest.raises(SharedAccessDenied):
        require_shared_assessment_access(
            db, actor_user_id=user.id, recipient_organization_id=org.id,
            assessment_id=assessment.id, requested_category="BODY_COMPOSITION",
        )


def test_revoked_recipient_membership_denies_access(db):
    user, org, assessment, _ = seed(db)
    membership = db.query(OrganizationMembership).filter_by(
        user_id=user.id, organization_id=org.id
    ).one()
    membership.status = RecordStatus.REVOKED
    membership.revoked_at = datetime.now(timezone.utc)
    db.flush()
    with pytest.raises(SharedAccessDenied):
        require_shared_assessment_access(
            db, actor_user_id=user.id, recipient_organization_id=org.id,
            assessment_id=assessment.id, requested_category="BODY_COMPOSITION",
        )
