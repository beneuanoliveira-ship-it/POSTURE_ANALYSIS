from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Assessment,
    AssessmentStatus,
    AuditEvent,
    MembershipRole,
    OrganizationMembership,
    RecordStatus,
    SharingScope,
    SharingStatus,
    StudentDataSharingAuthorization,
    StudentOrganizationLink,
)


class SharedAccessDenied(Exception):
    """Raised when a shared assessment is not explicitly authorized."""


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def require_shared_assessment_access(
    session: Session,
    *,
    actor_user_id: UUID,
    recipient_organization_id: UUID,
    assessment_id: UUID,
    requested_category: str,
    require_detailed: bool = False,
    now: datetime | None = None,
) -> Assessment:
    """Fail-closed read authorization for an assessment shared by another organization.

    actor_user_id must come from a verified authentication context, never request JSON.
    The caller owns the transaction and must commit the audit event with the read.
    """
    instant = _utc(now or datetime.now(timezone.utc))

    membership = session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == actor_user_id,
            OrganizationMembership.organization_id == recipient_organization_id,
            OrganizationMembership.status == RecordStatus.ACTIVE,
            OrganizationMembership.revoked_at.is_(None),
        )
    )
    permitted_roles = {
        MembershipRole.OWNER,
        MembershipRole.ADMIN,
        MembershipRole.PROFESSIONAL,
        MembershipRole.ASSISTANT,
        MembershipRole.READ_ONLY,
    }
    if membership is None or membership.role not in permitted_roles:
        raise SharedAccessDenied("No active membership in recipient organization")

    assessment = session.scalar(
        select(Assessment).where(
            Assessment.id == assessment_id,
            Assessment.organization_id != recipient_organization_id,
            Assessment.status == AssessmentStatus.COMPLETED,
        )
    )
    if assessment is None:
        raise SharedAccessDenied("Assessment not found or not shareable")

    links = session.scalars(
        select(StudentOrganizationLink).where(
            StudentOrganizationLink.student_id == assessment.student_id,
            StudentOrganizationLink.organization_id.in_(
                [assessment.organization_id, recipient_organization_id]
            ),
            StudentOrganizationLink.status == RecordStatus.ACTIVE,
            StudentOrganizationLink.revoked_at.is_(None),
        )
    ).all()
    active_orgs = {link.organization_id for link in links}
    if assessment.organization_id not in active_orgs or recipient_organization_id not in active_orgs:
        raise SharedAccessDenied("Student organization link is not active")

    grants = session.scalars(
        select(StudentDataSharingAuthorization).where(
            StudentDataSharingAuthorization.student_id == assessment.student_id,
            StudentDataSharingAuthorization.source_organization_id == assessment.organization_id,
            StudentDataSharingAuthorization.recipient_organization_id == recipient_organization_id,
            StudentDataSharingAuthorization.status == SharingStatus.ACTIVE,
            StudentDataSharingAuthorization.revoked_at.is_(None),
            StudentDataSharingAuthorization.granted_at.is_not(None),
            StudentDataSharingAuthorization.authorized_by_user_id.is_not(None),
            StudentDataSharingAuthorization.accepted_by_user_id.is_not(None),
            StudentDataSharingAuthorization.consent_text_version.is_not(None),
        )
    ).all()

    for grant in grants:
        if _utc(grant.expires_at) <= instant or _utc(grant.granted_at) > instant:
            continue
        if requested_category not in grant.data_categories:
            continue
        if require_detailed and grant.scope != SharingScope.READ_DETAILED:
            continue

        session.add(
            AuditEvent(
                organization_id=recipient_organization_id,
                actor_user_id=actor_user_id,
                action="SHARED_ASSESSMENT_READ",
                resource_type="ASSESSMENT",
                resource_id=assessment.id,
                metadata_minimal={
                    "source_organization_id": str(assessment.organization_id),
                    "data_category": requested_category,
                    "scope": grant.scope.value,
                    "authorization_id": str(grant.id),
                },
            )
        )
        return assessment

    raise SharedAccessDenied("No active authorization for requested category and scope")
