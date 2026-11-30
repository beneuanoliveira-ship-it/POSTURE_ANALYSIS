"""Enable fail-closed tenant isolation for assessment records.

Cross-organization sharing is intentionally NOT exposed by these base-table
policies. It must be served through a separately reviewed, column-minimizing
view/service so READ_SUMMARY cannot expose raw payloads or detailed results.
"""
from alembic import op

revision = "0002_assessment_rls"
down_revision = "0001_initial_domain"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION posture_current_user_id() RETURNS uuid
        LANGUAGE sql STABLE PARALLEL SAFE
        AS $$
            SELECT NULLIF(current_setting('app.user_id', true), '')::uuid
        $$
    """)

    op.execute("ALTER TABLE assessments ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE assessments FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY assessment_tenant_select ON assessments
        FOR SELECT
        USING (
            EXISTS (
                SELECT 1
                FROM organization_memberships m
                WHERE m.organization_id = assessments.organization_id
                  AND m.user_id = posture_current_user_id()
                  AND m.status = 'ACTIVE'
                  AND m.revoked_at IS NULL
            )
        )
    """)

    op.execute("ALTER TABLE assessment_results ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE assessment_results FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY assessment_result_tenant_select ON assessment_results
        FOR SELECT
        USING (
            EXISTS (
                SELECT 1
                FROM assessments a
                WHERE a.id = assessment_results.assessment_id
                  AND a.organization_id = assessment_results.organization_id
            )
        )
    """)


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS assessment_result_tenant_select ON assessment_results")
    op.execute("ALTER TABLE assessment_results DISABLE ROW LEVEL SECURITY")
    op.execute("DROP POLICY IF EXISTS assessment_tenant_select ON assessments")
    op.execute("ALTER TABLE assessments DISABLE ROW LEVEL SECURITY")
    op.execute("DROP FUNCTION IF EXISTS posture_current_user_id()")
