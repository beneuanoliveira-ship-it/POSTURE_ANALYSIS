import enum
import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON, Boolean, CheckConstraint, Date, DateTime, Enum, ForeignKey,
    ForeignKeyConstraint, Index, String, Text, UniqueConstraint, Uuid, func
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class MembershipRole(str, enum.Enum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    PROFESSIONAL = "PROFESSIONAL"
    ASSISTANT = "ASSISTANT"
    READ_ONLY = "READ_ONLY"


class RecordStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REVOKED = "REVOKED"


class AssessmentModality(str, enum.Enum):
    POSTURAL = "POSTURAL"
    BODY_COMPOSITION = "BODY_COMPOSITION"
    CARDIORESPIRATORY = "CARDIORESPIRATORY"


class AssessmentStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    IN_REVIEW = "IN_REVIEW"
    COMPLETED = "COMPLETED"
    VOIDED = "VOIDED"


class ResultOrigin(str, enum.Enum):
    MEASURED = "MEASURED"
    CALCULATED = "CALCULATED"
    ESTIMATED = "ESTIMATED"
    OBSERVED = "OBSERVED"
    CLASSIFIED = "CLASSIFIED"


class SharingStatus(str, enum.Enum):
    PENDING_STUDENT = "PENDING_STUDENT"
    PENDING_RECIPIENT = "PENDING_RECIPIENT"
    ACTIVE = "ACTIVE"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"
    DENIED = "DENIED"


class SharingScope(str, enum.Enum):
    READ_SUMMARY = "READ_SUMMARY"
    READ_DETAILED = "READ_DETAILED"


class StudentAuthorityType(str, enum.Enum):
    STUDENT = "STUDENT"
    LEGAL_GUARDIAN = "LEGAL_GUARDIAN"
    LEGALLY_AUTHORIZED_REPRESENTATIVE = "LEGALLY_AUTHORIZED_REPRESENTATIVE"


class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("identity_provider", "provider_subject", name="uq_user_external_identity"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    identity_provider: Mapped[str] = mapped_column(String(80), nullable=False)
    provider_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    email_normalized: Mapped[str | None] = mapped_column(String(254))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class OrganizationMembership(Base):
    __tablename__ = "organization_memberships"
    __table_args__ = (
        UniqueConstraint("organization_id", "user_id", name="uq_membership_org_user"),
        UniqueConstraint("id", "organization_id", name="uq_membership_id_org"),
        Index("ix_membership_user_status", "user_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    role: Mapped[MembershipRole] = mapped_column(Enum(MembershipRole, name="membership_role"), nullable=False)
    status: Mapped[RecordStatus] = mapped_column(Enum(RecordStatus, name="membership_status"), default=RecordStatus.ACTIVE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ProfessionalProfile(Base):
    __tablename__ = "professional_profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Student(Base):
    __tablename__ = "students"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    date_of_birth: Mapped[date | None] = mapped_column(Date())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class StudentOrganizationLink(Base):
    __tablename__ = "student_organization_links"
    __table_args__ = (
        UniqueConstraint("student_id", "organization_id", name="uq_student_org_link"),
        UniqueConstraint("student_id", "organization_id", "id", name="uq_student_org_link_composite"),
        Index("ix_student_link_org_status", "organization_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id", ondelete="RESTRICT"), nullable=False)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[RecordStatus] = mapped_column(Enum(RecordStatus, name="student_link_status"), default=RecordStatus.ACTIVE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Assessment(Base):
    __tablename__ = "assessments"
    __table_args__ = (
        ForeignKeyConstraint(
            ["student_id", "organization_id"],
            ["student_organization_links.student_id", "student_organization_links.organization_id"],
            name="fk_assessment_student_org_link",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["created_by_membership_id", "organization_id"],
            ["organization_memberships.id", "organization_memberships.organization_id"],
            name="fk_assessment_creator_membership_org",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "organization_id", name="uq_assessment_id_org"),
        Index("ix_assessment_student_time", "student_id", "performed_at"),
        CheckConstraint("length(protocol_name) > 0", name="ck_assessment_protocol_required"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    created_by_membership_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    modality: Mapped[AssessmentModality] = mapped_column(Enum(AssessmentModality, name="assessment_modality"), nullable=False)
    status: Mapped[AssessmentStatus] = mapped_column(Enum(AssessmentStatus, name="assessment_status"), default=AssessmentStatus.DRAFT, nullable=False)
    protocol_name: Mapped[str] = mapped_column(String(160), nullable=False)
    protocol_version: Mapped[str | None] = mapped_column(String(40))
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    input_schema_version: Mapped[str] = mapped_column(String(40), nullable=False, default="1")
    raw_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class AssessmentResult(Base):
    __tablename__ = "assessment_results"
    __table_args__ = (
        ForeignKeyConstraint(["assessment_id", "organization_id"], ["assessments.id", "assessments.organization_id"], name="fk_result_assessment_org", ondelete="RESTRICT"),
        Index("ix_result_assessment_variable", "assessment_id", "variable_code"),
        CheckConstraint("length(variable_code) > 0", name="ck_result_variable_required"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    variable_code: Mapped[str] = mapped_column(String(100), nullable=False)
    label: Mapped[str] = mapped_column(String(160), nullable=False)
    value: Mapped[Any] = mapped_column(JSON, nullable=False)
    unit: Mapped[str | None] = mapped_column(String(40))
    origin: Mapped[ResultOrigin] = mapped_column(Enum(ResultOrigin, name="result_origin"), nullable=False)
    method_code: Mapped[str | None] = mapped_column(String(100))
    method_version: Mapped[str | None] = mapped_column(String(40))
    equipment_model: Mapped[str | None] = mapped_column(String(160))
    quality_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    derived_from_result_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("assessment_results.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class StudentDataSharingAuthorization(Base):
    __tablename__ = "student_data_sharing_authorizations"
    __table_args__ = (
        ForeignKeyConstraint(["student_id", "source_organization_id"], ["student_organization_links.student_id", "student_organization_links.organization_id"], name="fk_share_source_student_link", ondelete="RESTRICT"),
        ForeignKeyConstraint(["student_id", "recipient_organization_id"], ["student_organization_links.student_id", "student_organization_links.organization_id"], name="fk_share_recipient_student_link", ondelete="RESTRICT"),
        CheckConstraint("source_organization_id <> recipient_organization_id", name="ck_share_organizations_differ"),
        CheckConstraint("length(purpose) > 0", name="ck_share_purpose_required"),
        Index("ix_share_lookup", "student_id", "source_organization_id", "recipient_organization_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    source_organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    recipient_organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[SharingStatus] = mapped_column(Enum(SharingStatus, name="sharing_status"), default=SharingStatus.PENDING_STUDENT, nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    data_categories: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    scope: Mapped[SharingScope] = mapped_column(Enum(SharingScope, name="sharing_scope"), nullable=False)
    authorized_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))
    accepted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))
    consent_text_version: Mapped[str] = mapped_column(String(40), nullable=False)
    evidence_reference: Mapped[str | None] = mapped_column(String(500))
    granted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (Index("ix_audit_org_created", "organization_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"))
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    metadata_minimal: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class StudentIdentityAccess(Base):
    __tablename__ = "student_identity_access"
    __table_args__ = (
        UniqueConstraint("student_id", "user_id", name="uq_student_identity_user"),
        Index("ix_student_identity_user_status", "user_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id", ondelete="RESTRICT"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    authority_type: Mapped[StudentAuthorityType] = mapped_column(Enum(StudentAuthorityType, name="student_authority_type"), nullable=False)
    status: Mapped[RecordStatus] = mapped_column(Enum(RecordStatus, name="student_identity_status"), default=RecordStatus.ACTIVE, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    evidence_reference: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
