"""Create initial shared assessment schema.

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

assessment_modality = postgresql.ENUM(
    "POSTURAL", "CARDIORESPIRATORY", name="assessment_modality", create_type=False
)
assessment_status = postgresql.ENUM(
    "DRAFT", "IN_REVIEW", "COMPLETED", "VOIDED", name="assessment_status", create_type=False
)
result_origin = postgresql.ENUM(
    "MEASURED", "CALCULATED", "ESTIMATED", name="result_origin", create_type=False
)


def upgrade() -> None:
    bind = op.get_bind()
    assessment_modality.create(bind, checkfirst=True)
    assessment_status.create(bind, checkfirst=True)
    result_origin.create(bind, checkfirst=True)

    op.create_table(
        "professionals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("full_name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("email", name="uq_professionals_email"),
    )
    op.create_index("ix_professionals_email", "professionals", ["email"], unique=True)

    op.create_table(
        "students",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("full_name", sa.String(length=160), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_students_full_name", "students", ["full_name"], unique=False)

    op.create_table(
        "assessments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("student_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("professional_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("modality", assessment_modality, nullable=False),
        sa.Column("status", assessment_status, nullable=False),
        sa.Column("result_origin", result_origin, nullable=True),
        sa.Column("protocol_name", sa.String(length=160), nullable=False),
        sa.Column("protocol_version", sa.String(length=40), nullable=True),
        sa.Column("performed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("results", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("source_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("protocol_version IS NULL OR length(protocol_version) > 0", name="ck_assessment_protocol_version_nonempty"),
        sa.ForeignKeyConstraint(["professional_id"], ["professionals.id"], name="fk_assessments_professional_id_professionals", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], name="fk_assessments_student_id_students", ondelete="RESTRICT"),
    )
    op.create_index("ix_assessments_student_performed_at", "assessments", ["student_id", "performed_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_assessments_student_performed_at", table_name="assessments")
    op.drop_table("assessments")
    op.drop_index("ix_students_full_name", table_name="students")
    op.drop_table("students")
    op.drop_index("ix_professionals_email", table_name="professionals")
    op.drop_table("professionals")
    result_origin.drop(op.get_bind(), checkfirst=True)
    assessment_status.drop(op.get_bind(), checkfirst=True)
    assessment_modality.drop(op.get_bind(), checkfirst=True)
