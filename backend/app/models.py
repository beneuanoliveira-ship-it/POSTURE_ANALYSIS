import enum
import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class AssessmentModality(str, enum.Enum):
    POSTURAL = "postural"
    CARDIORESPIRATORY = "cardiorespiratory"


class AssessmentStatus(str, enum.Enum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    COMPLETED = "completed"
    VOIDED = "voided"


class ResultOrigin(str, enum.Enum):
    MEASURED = "measured"
    CALCULATED = "calculated"
    ESTIMATED = "estimated"


class Professional(Base):
    __tablename__ = "professionals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    assessments: Mapped[list["Assessment"]] = relationship(back_populates="professional")


class Student(Base):
    __tablename__ = "students"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    assessments: Mapped[list["Assessment"]] = relationship(back_populates="student")


class Assessment(Base):
    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint("protocol_version IS NULL OR length(protocol_version) > 0", name="ck_assessment_protocol_version_nonempty"),
        Index("ix_assessments_student_performed_at", "student_id", "performed_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("students.id", ondelete="RESTRICT"), nullable=False)
    professional_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("professionals.id", ondelete="RESTRICT"), nullable=False)
    modality: Mapped[AssessmentModality] = mapped_column(Enum(AssessmentModality, name="assessment_modality"), nullable=False)
    status: Mapped[AssessmentStatus] = mapped_column(Enum(AssessmentStatus, name="assessment_status"), default=AssessmentStatus.DRAFT, nullable=False)
    result_origin: Mapped[ResultOrigin | None] = mapped_column(Enum(ResultOrigin, name="result_origin"), nullable=True)
    protocol_name: Mapped[str] = mapped_column(String(160), nullable=False)
    protocol_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    results: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    source_metadata: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    student: Mapped[Student] = relationship(back_populates="assessments")
    professional: Mapped[Professional] = relationship(back_populates="assessments")
