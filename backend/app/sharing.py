from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Assessment,
    AssessmentStatus,
    OrganizationMembership,
    RecordStatus,
    SharingScope,
    SharingStatus,
    StudentDataSharingAuthorization,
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

    The caller must obtain actor_user_id from a verified authentication context.
    Never pass an untrusted user or organization identifier from request JSON.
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
    if membership is None or membership.role not in {
        # Only operational roles that may consult student records.
        membership.role.OWNER if membership else None,
        membership.role.ADMIN if membership else None,
        membership.role.PROFESSIONAL if membership else None,
        membership.role.ASSISTANT if membership else None,
        membership.role.READ_ONLY if membership else None,
    }:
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

    grants = session.scalars(
        select(StudentDataSharingAuthorization).where(
            StudentDataSharingAuthorization.student_id == assessment.student_id,
            StudentDataSharingAuthorization.source_organization_id == assessment.organization_id,
            StudentDataSharingAuthorization.recipient_organization_id == recipient_organization_id,
            StudentDataSharingAuthorization.status == SharingStatus.ACTIVE,
            StudentDataSharingAuthorization.revoked_at.is_(None),
            StudentDataSharingAuthorization.granted_at.is_not(None),
        )
    ).all()

    for grant in grants:
        if _utc(grant.expires_at) <= instant or _utc(grant.granted_at) > instant:
            continue
        if requested_category not in grant.data_categories:
            continue
        if require_detailed and grant.scope != SharingScope.READ_DETAILED:
            continue
        return assessment

    raise SharedAccessDenied("No active authorization for requested category and scope")
