from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AuditEvent,
    MembershipRole,
    OrganizationMembership,
    RecordStatus,
    SharingScope,
    SharingStatus,
    StudentDataSharingAuthorization,
    StudentIdentityAccess,
    StudentOrganizationLink,
)

ALLOWED_CATEGORIES = {
    "POSTURAL",
    "BODY_COMPOSITION",
    "CARDIORESPIRATORY",
    "IDENTIFICATION",
    "REPORTS",
}
SOURCE_INVITER_ROLES = {
    MembershipRole.OWNER,
    MembershipRole.ADMIN,
    MembershipRole.PROFESSIONAL,
}
RECIPIENT_APPROVER_ROLES = {MembershipRole.OWNER, MembershipRole.ADMIN}


class ConsentWorkflowDenied(Exception):
    """Raised when a sharing state transition is not authorized."""


class ConsentWorkflowExpired(ConsentWorkflowDenied):
    """Raised after persisting an expired authorization transition."""


def _active_student_authority(
    session: Session, *, student_id: UUID, actor_user_id: UUID, now: datetime
) -> StudentIdentityAccess | None:
    rows = session.scalars(
        select(StudentIdentityAccess).where(
            StudentIdentityAccess.student_id == student_id,
            StudentIdentityAccess.user_id == actor_user_id,
            StudentIdentityAccess.status == RecordStatus.ACTIVE,
            StudentIdentityAccess.verified_at.is_not(None),
        )
    ).all()
    for row in rows:
        if row.expires_at is None or row.expires_at > now:
            return row
    return None


def create_sharing_invitation(
    session: Session,
    *,
    actor_user_id: UUID,
    student_id: UUID,
    source_organization_id: UUID,
    recipient_organization_id: UUID,
    purpose: str,
    data_categories: list[str],
    scope: SharingScope,
    consent_text_version: str,
    expires_at: datetime,
    now: datetime | None = None,
) -> StudentDataSharingAuthorization:
    instant = now or datetime.now(timezone.utc)
    if source_organization_id == recipient_organization_id:
        raise ConsentWorkflowDenied("Source and recipient organizations must differ")
    if not purpose.strip() or not consent_text_version.strip():
        raise ConsentWorkflowDenied("Purpose and consent text version are required")
    if not data_categories or len(set(data_categories)) != len(data_categories):
        raise ConsentWorkflowDenied("Select one or more unique data categories")
    if not set(data_categories).issubset(ALLOWED_CATEGORIES):
        raise ConsentWorkflowDenied("Unsupported data category")
    if expires_at.tzinfo is None or not instant < expires_at <= instant + timedelta(days=90):
        raise ConsentWorkflowDenied("Authorization must expire within 90 days")

    inviter = session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == actor_user_id,
            OrganizationMembership.organization_id == source_organization_id,
            OrganizationMembership.status == RecordStatus.ACTIVE,
            OrganizationMembership.revoked_at.is_(None),
        )
    )
    if inviter is None or inviter.role not in SOURCE_INVITER_ROLES:
        raise ConsentWorkflowDenied("Actor cannot invite sharing from source organization")

    active_links = session.scalars(
        select(StudentOrganizationLink).where(
            StudentOrganizationLink.student_id == student_id,
            StudentOrganizationLink.organization_id.in_(
                [source_organization_id, recipient_organization_id]
            ),
            StudentOrganizationLink.status == RecordStatus.ACTIVE,
            StudentOrganizationLink.revoked_at.is_(None),
        )
    ).all()
    if {link.organization_id for link in active_links} != {
        source_organization_id, recipient_organization_id
    }:
        raise ConsentWorkflowDenied("Student must have active links to both organizations")

    grant = StudentDataSharingAuthorization(
        student_id=student_id,
        source_organization_id=source_organization_id,
        recipient_organization_id=recipient_organization_id,
        status=SharingStatus.PENDING_STUDENT,
        purpose=purpose.strip(),
        data_categories=sorted(data_categories),
        scope=scope,
        consent_text_version=consent_text_version,
        expires_at=expires_at,
    )
    session.add(grant)
    session.flush()
    session.add(AuditEvent(
        organization_id=source_organization_id,
        actor_user_id=actor_user_id,
        action="SHARING_INVITATION_CREATED",
        resource_type="SHARING_AUTHORIZATION",
        resource_id=grant.id,
        metadata_minimal={"recipient_organization_id": str(recipient_organization_id)},
    ))
    return grant


def confirm_student_authorization(
    session: Session,
    *,
    authorization_id: UUID,
    actor_user_id: UUID,
    now: datetime | None = None,
) -> StudentDataSharingAuthorization:
    instant = now or datetime.now(timezone.utc)
    grant = session.get(StudentDataSharingAuthorization, authorization_id)
    if grant is None or grant.status != SharingStatus.PENDING_STUDENT:
        raise ConsentWorkflowDenied("Authorization is not awaiting student confirmation")
    if grant.expires_at <= instant:
        grant.status = SharingStatus.EXPIRED
        session.add(AuditEvent(
            organization_id=grant.source_organization_id,
            actor_user_id=actor_user_id,
            action="SHARING_INVITATION_EXPIRED",
            resource_type="SHARING_AUTHORIZATION",
            resource_id=grant.id,
            metadata_minimal={"transition": "student_confirmation"},
        ))
        session.flush()
        raise ConsentWorkflowExpired("Authorization invitation has expired")

    identity = _active_student_authority(
        session, student_id=grant.student_id, actor_user_id=actor_user_id, now=instant
    )
    if identity is None:
        raise ConsentWorkflowDenied("Actor has no verified authority for this student")

    grant.authorized_by_user_id = actor_user_id
    grant.evidence_reference = identity.evidence_reference
    grant.granted_at = instant
    grant.status = SharingStatus.PENDING_RECIPIENT
    session.add(AuditEvent(
        organization_id=grant.source_organization_id,
        actor_user_id=actor_user_id,
        action="STUDENT_SHARING_AUTHORIZED",
        resource_type="SHARING_AUTHORIZATION",
        resource_id=grant.id,
        metadata_minimal={"recipient_organization_id": str(grant.recipient_organization_id)},
    ))
    session.flush()
    return grant


def accept_sharing_invitation(
    session: Session,
    *,
    authorization_id: UUID,
    actor_user_id: UUID,
    now: datetime | None = None,
) -> StudentDataSharingAuthorization:
    instant = now or datetime.now(timezone.utc)
    grant = session.get(StudentDataSharingAuthorization, authorization_id)
    if grant is None or grant.status != SharingStatus.PENDING_RECIPIENT:
        raise ConsentWorkflowDenied("Authorization is not awaiting recipient acceptance")
    if grant.expires_at <= instant:
        grant.status = SharingStatus.EXPIRED
        session.add(AuditEvent(
            organization_id=grant.recipient_organization_id,
            actor_user_id=actor_user_id,
            action="SHARING_INVITATION_EXPIRED",
            resource_type="SHARING_AUTHORIZATION",
            resource_id=grant.id,
            metadata_minimal={"transition": "recipient_acceptance"},
        ))
        session.flush()
        raise ConsentWorkflowExpired("Authorization invitation has expired")

    membership = session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == actor_user_id,
            OrganizationMembership.organization_id == grant.recipient_organization_id,
            OrganizationMembership.status == RecordStatus.ACTIVE,
            OrganizationMembership.revoked_at.is_(None),
        )
    )
    if membership is None or membership.role not in RECIPIENT_APPROVER_ROLES:
        raise ConsentWorkflowDenied("Only recipient organization owners/admins may accept")

    grant.accepted_by_user_id = actor_user_id
    grant.status = SharingStatus.ACTIVE
    session.add(AuditEvent(
        organization_id=grant.recipient_organization_id,
        actor_user_id=actor_user_id,
        action="SHARING_INVITATION_ACCEPTED",
        resource_type="SHARING_AUTHORIZATION",
        resource_id=grant.id,
        metadata_minimal={"source_organization_id": str(grant.source_organization_id)},
    ))
    session.flush()
    return grant


def revoke_student_authorization(
    session: Session,
    *,
    authorization_id: UUID,
    actor_user_id: UUID,
    now: datetime | None = None,
) -> StudentDataSharingAuthorization:
    instant = now or datetime.now(timezone.utc)
    grant = session.get(StudentDataSharingAuthorization, authorization_id)
    if grant is None or grant.status not in {
        SharingStatus.PENDING_STUDENT,
        SharingStatus.PENDING_RECIPIENT,
        SharingStatus.ACTIVE,
    }:
        raise ConsentWorkflowDenied("Authorization cannot be revoked in its current state")

    identity = _active_student_authority(
        session, student_id=grant.student_id, actor_user_id=actor_user_id, now=instant
    )
    if identity is None:
        raise ConsentWorkflowDenied("Only the verified student or representative may revoke")

    grant.status = SharingStatus.REVOKED
    grant.revoked_at = instant
    session.add(AuditEvent(
        organization_id=grant.source_organization_id,
        actor_user_id=actor_user_id,
        action="STUDENT_SHARING_REVOKED",
        resource_type="SHARING_AUTHORIZATION",
        resource_id=grant.id,
        metadata_minimal={"recipient_organization_id": str(grant.recipient_organization_id)},
    ))
    session.flush()
    return grant
