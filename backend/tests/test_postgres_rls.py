"""RLS tests use a non-owner role to exercise PostgreSQL row policies."""
import os
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.models import (
    Assessment, AssessmentModality, AssessmentResult, AssessmentStatus,
    MembershipRole, Organization, OrganizationMembership, RecordStatus,
    ResultOrigin, Student, StudentOrganizationLink, User,
)

DATABASE_URL = os.getenv("POSTGRES_TEST_URL")
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="POSTGRES_TEST_URL is not configured")


@pytest.fixture()
def engine():
    value = create_engine(DATABASE_URL)
    with value.begin() as connection:
        connection.execute(text("""
            DO $$ BEGIN
                IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'posture_rls_test') THEN
                    CREATE ROLE posture_rls_test NOLOGIN NOSUPERUSER NOBYPASSRLS;
                END IF;
            END $$
        """))
        connection.execute(text("GRANT USAGE ON SCHEMA public TO posture_rls_test"))
        connection.execute(text(
            "GRANT SELECT ON assessments, assessment_results, organization_memberships "
            "TO posture_rls_test"
        ))
    yield value
    value.dispose()


def test_rls_limits_assessments_and_results_to_active_organization_membership(engine):
    user_a = User(identity_provider="test", provider_subject=str(uuid4()))
    user_b = User(identity_provider="test", provider_subject=str(uuid4()))
    org_a, org_b = Organization(name="RLS A"), Organization(name="RLS B")
    student_a, student_b = Student(full_name="Student A"), Student(full_name="Student B")
    with Session(engine) as setup:
        setup.add_all([user_a, user_b, org_a, org_b, student_a, student_b])
        setup.flush()
        user_a_id = user_a.id
        member_a = OrganizationMembership(
            organization_id=org_a.id, user_id=user_a.id,
            role=MembershipRole.PROFESSIONAL, status=RecordStatus.ACTIVE,
        )
        member_b = OrganizationMembership(
            organization_id=org_b.id, user_id=user_b.id,
            role=MembershipRole.PROFESSIONAL, status=RecordStatus.ACTIVE,
        )
        link_a = StudentOrganizationLink(
            student_id=student_a.id, organization_id=org_a.id, status=RecordStatus.ACTIVE
        )
        link_b = StudentOrganizationLink(
            student_id=student_b.id, organization_id=org_b.id, status=RecordStatus.ACTIVE
        )
        setup.add_all([member_a, member_b, link_a, link_b])
        setup.flush()
        assessment_a = Assessment(
            organization_id=org_a.id, student_id=student_a.id,
            created_by_membership_id=member_a.id, modality=AssessmentModality.POSTURAL,
            status=AssessmentStatus.COMPLETED, protocol_name="RLS protocol",
            performed_at=datetime.now(timezone.utc), input_schema_version="1",
        )
        assessment_b = Assessment(
            organization_id=org_b.id, student_id=student_b.id,
            created_by_membership_id=member_b.id, modality=AssessmentModality.POSTURAL,
            status=AssessmentStatus.COMPLETED, protocol_name="RLS protocol",
            performed_at=datetime.now(timezone.utc), input_schema_version="1",
        )
        setup.add_all([assessment_a, assessment_b])
        setup.flush()
        result_a = AssessmentResult(
            assessment_id=assessment_a.id, organization_id=org_a.id,
            variable_code="ANGLE_TEST", label="Angle", value=12,
            origin=ResultOrigin.MEASURED,
        )
        result_b = AssessmentResult(
            assessment_id=assessment_b.id, organization_id=org_b.id,
            variable_code="ANGLE_TEST", label="Angle", value=25,
            origin=ResultOrigin.MEASURED,
        )
        setup.add_all([result_a, result_b])
        setup.commit()
        assessment_a_id, result_a_id = assessment_a.id, result_a.id

    with engine.connect() as connection:
        with connection.begin():
            connection.execute(text("SET LOCAL ROLE posture_rls_test"))
            connection.execute(
                text("SELECT set_config('app.user_id', :uid, true)"),
                {"uid": str(user_a_id)},
            )
            visible_assessments = connection.execute(
                text("SELECT id FROM assessments ORDER BY id")
            ).scalars().all()
            visible_results = connection.execute(
                text("SELECT id FROM assessment_results ORDER BY id")
            ).scalars().all()
            assert visible_assessments == [assessment_a_id]
            assert visible_results == [result_a_id]
