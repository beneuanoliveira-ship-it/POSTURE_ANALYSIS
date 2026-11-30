"""Initial POSTURE_ANALYSIS shared-history domain schema.

This bootstrap revision creates the SQLAlchemy domain metadata as one atomic
initial schema. Once deployed, future revisions must use explicit Alembic
operations and must never rewrite this revision.
"""
from alembic import op

from app.models import Base

revision = "0001_initial_domain"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind(), checkfirst=False)


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind(), checkfirst=False)
