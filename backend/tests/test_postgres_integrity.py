"""PostgreSQL-only tests for database-enforced organization boundaries."""
import os
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Assessment,
    AssessmentModality,
    AssessmentStatus,
    MembershipRole,
    Organization,
    OrganizationMembership,
    RecordStatus,
    SharingScope,
    SharingStatus,
    Student,
    StudentDataSharingAuthorization,
    StudentOrganizationLink,
    User,
)

DATABASE_URL = os.getenv("POSTGRES_TEST_URL")
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="POSTGRES_TEST_URL is not configured")


@pytest.fixture()
def db():
    engine = create_engine(DATABASE_URL)
    with Session(engine) as session:
        transaction = session.begin()
        try:
            yield session
        finally:
            transaction.rollback()
    engine.dispose()


def seed_two_orgs(session):
    org_a = Organization(name="Org A")
    org_b = Organization(name="Org B")
    user_a = User(identity_provider="test", provider_subject=str(uuid4()))
    user_b = User(identity_provider="test", provider_subject=str(uuid4()))
    student = Student(full_name="Test Student")
    session.add_all([org_a, org_b, user_a, user_b, student])
    session.flush()

    member_a = OrganizationMembership(
        organization_id=org_a.id, user_id=user_a.id,
        role=MembershipRole.PROFESSIONAL, status=RecordStatus.ACTIVE,
    )
    member_b = OrganizationMembership(
        organization_id=org_b.id, user_id=user_b.id,
        role=MembershipRole.ADMIN, status=RecordStatus.ACTIVE,
    )
    link_a = StudentOrganizationLink(
        student_id=student.id, organization_id=org_a.id, status=RecordStatus.ACTIVE,
    )
    session.add_all([member_a, member_b, link_a])
    session.flush()
    return org_a, org_b, student, member_a, member_b


def test_assessment_cannot_claim_student_link_from_another_org(db):
    org_a, org_b, student, _, member_b = seed_two_orgs(db)
    invalid = Assessment(
        organization_id=org_b.id,
        student_id=student.id,
        created_by_membership_id=member_b.id,
        modality=AssessmentModality.POSTURAL,
        status=AssessmentStatus.COMPLETED,
        protocol_name="Protocol test",
        performed_at=datetime.now(timezone.utc),
        input_schema_version="1",
    )
    db.add(invalid)
    with pytest.raises(IntegrityError):
        db.flush()


def test_sharing_authorization_requires_student_link_in_both_orgs(db):
    org_a, org_b, student, _, _ = seed_two_orgs(db)
    invalid = StudentDataSharingAuthorization(
        student_id=student.id,
        source_organization_id=org_a.id,
        recipient_organization_id=org_b.id,
        status=SharingStatus.PENDING_STUDENT,
        purpose="Continuity of care",
        data_categories=["POSTURAL"],
        scope=SharingScope.READ_SUMMARY,
        consent_text_version="v1",
        expires_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
    )
    db.add(invalid)
    with pytest.raises(IntegrityError):
        db.flush()
