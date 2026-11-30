"""Consent-gated, audited cross-organization history reader."""
from alembic import op
revision = "0003_shared_history_read"
down_revision = "0002_assessment_rls"
branch_labels = None
depends_on = None

def upgrade():
    op.execute("""
    CREATE FUNCTION public.posture_shared_assessment_history(p_assessment_id uuid, p_recipient_organization_id uuid)
    RETURNS TABLE(assessment_id uuid, source_organization_id uuid, modality text, protocol_name text,
      protocol_version text, performed_at timestamptz, sharing_scope text, result_id uuid,
      variable_code text, result_label text, result_value json, result_unit text, result_origin text)
    LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public AS $fn$
    DECLARE
      v_actor uuid; v_assessment public.assessments%ROWTYPE;
      v_grant public.student_data_sharing_authorizations%ROWTYPE;
    BEGIN
      v_actor := public.posture_current_user_id();
      IF v_actor IS NULL OR p_recipient_organization_id IS NULL OR p_assessment_id IS NULL THEN
        RAISE EXCEPTION 'Shared history access denied' USING ERRCODE='42501';
      END IF;
      IF NOT EXISTS (SELECT 1 FROM public.organization_memberships m
        WHERE m.user_id=v_actor AND m.organization_id=p_recipient_organization_id
        AND m.status='ACTIVE' AND m.revoked_at IS NULL) THEN
        RAISE EXCEPTION 'Shared history access denied' USING ERRCODE='42501';
      END IF;
      SELECT a.* INTO v_assessment FROM public.assessments a
        WHERE a.id=p_assessment_id AND a.organization_id<>p_recipient_organization_id
        AND a.status='COMPLETED';
      IF NOT FOUND THEN RAISE EXCEPTION 'Shared history access denied' USING ERRCODE='42501'; END IF;
      IF NOT EXISTS (SELECT 1 FROM public.student_organization_links l
        WHERE l.student_id=v_assessment.student_id AND l.organization_id=v_assessment.organization_id
        AND l.status='ACTIVE' AND l.revoked_at IS NULL)
        OR NOT EXISTS (SELECT 1 FROM public.student_organization_links l
        WHERE l.student_id=v_assessment.student_id AND l.organization_id=p_recipient_organization_id
        AND l.status='ACTIVE' AND l.revoked_at IS NULL) THEN
        RAISE EXCEPTION 'Shared history access denied' USING ERRCODE='42501';
      END IF;
      SELECT s.* INTO v_grant FROM public.student_data_sharing_authorizations s
        WHERE s.student_id=v_assessment.student_id
        AND s.source_organization_id=v_assessment.organization_id
        AND s.recipient_organization_id=p_recipient_organization_id
        AND s.status='ACTIVE' AND s.revoked_at IS NULL
        AND s.authorized_by_user_id IS NOT NULL AND s.accepted_by_user_id IS NOT NULL
        AND s.granted_at IS NOT NULL AND s.granted_at<=pg_catalog.now()
        AND s.expires_at>pg_catalog.now() AND s.consent_text_version IS NOT NULL
        AND s.data_categories::jsonb ? v_assessment.modality::text
        ORDER BY s.granted_at DESC LIMIT 1;
      IF NOT FOUND THEN RAISE EXCEPTION 'Shared history access denied' USING ERRCODE='42501'; END IF;
      INSERT INTO public.audit_events(id,organization_id,actor_user_id,action,resource_type,resource_id,metadata_minimal)
      VALUES(pg_catalog.gen_random_uuid(),p_recipient_organization_id,v_actor,'SHARED_ASSESSMENT_READ','ASSESSMENT',v_assessment.id,
        pg_catalog.json_build_object('source_organization_id',v_assessment.organization_id,
          'modality',v_assessment.modality::text,'scope',v_grant.scope::text,'authorization_id',v_grant.id));
      RETURN QUERY SELECT v_assessment.id,v_assessment.organization_id,v_assessment.modality::text,
        v_assessment.protocol_name::text,v_assessment.protocol_version::text,v_assessment.performed_at,v_grant.scope::text,
        r.id, CASE WHEN v_grant.scope='READ_DETAILED' THEN r.variable_code::text ELSE NULL END,
        CASE WHEN v_grant.scope='READ_DETAILED' THEN r.label::text ELSE NULL END,
        CASE WHEN v_grant.scope='READ_DETAILED' THEN r.value ELSE NULL END,
        CASE WHEN v_grant.scope='READ_DETAILED' THEN r.unit::text ELSE NULL END,
        CASE WHEN v_grant.scope='READ_DETAILED' THEN r.origin::text ELSE NULL END
      FROM (SELECT 1) seed LEFT JOIN public.assessment_results r
        ON r.assessment_id=v_assessment.id AND r.organization_id=v_assessment.organization_id;
    END $fn$;
    """)
    op.execute("REVOKE ALL ON FUNCTION public.posture_shared_assessment_history(uuid, uuid) FROM PUBLIC")

def downgrade():
    op.execute("DROP FUNCTION IF EXISTS public.posture_shared_assessment_history(uuid, uuid)")
