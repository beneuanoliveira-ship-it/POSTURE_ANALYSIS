"""PostgreSQL checks for shared-history consent, redaction and revocation."""
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from app.models import *

URL=os.getenv("POSTGRES_TEST_URL")
pytestmark=pytest.mark.skipif(not URL,reason="POSTGRES_TEST_URL is not configured")

def test_shared_history_requires_consent_redacts_summary_and_honors_revocation():
    engine=create_engine(URL)
    try:
        with engine.begin() as c:
            c.execute(text("""DO $$ BEGIN IF NOT EXISTS
              (SELECT 1 FROM pg_roles WHERE rolname='posture_share_test')
              THEN CREATE ROLE posture_share_test NOLOGIN NOSUPERUSER NOBYPASSRLS; END IF; END $$"""))
            c.execute(text("GRANT USAGE ON SCHEMA public TO posture_share_test"))\n            c.execute(text("GRANT SELECT ON audit_events TO posture_share_test"))
            c.execute(text("""GRANT EXECUTE ON FUNCTION
              public.posture_shared_assessment_history(uuid,uuid) TO posture_share_test"""))
        now=datetime.now(timezone.utc)
        with Session(engine) as s:
            src,dst=Organization(name="Share source"),Organization(name="Share recipient")
            u1=User(identity_provider="test",provider_subject=str(uuid4()))
            u2=User(identity_provider="test",provider_subject=str(uuid4()))
            student=Student(full_name="Consent test")
            s.add_all([src,dst,u1,u2,student]); s.flush()
            m1=OrganizationMembership(organization_id=src.id,user_id=u1.id,role=MembershipRole.PROFESSIONAL,status=RecordStatus.ACTIVE)
            m2=OrganizationMembership(organization_id=dst.id,user_id=u2.id,role=MembershipRole.READ_ONLY,status=RecordStatus.ACTIVE)
            s.add_all([m1,m2]); s.flush()
            s.add_all([StudentOrganizationLink(student_id=student.id,organization_id=src.id,status=RecordStatus.ACTIVE),
              StudentOrganizationLink(student_id=student.id,organization_id=dst.id,status=RecordStatus.ACTIVE)])
            s.flush()\n            a=Assessment(organization_id=src.id,student_id=student.id,created_by_membership_id=m1.id,
              modality=AssessmentModality.POSTURAL,status=AssessmentStatus.COMPLETED,
              protocol_name="Postural protocol",protocol_version="1",performed_at=now,
              input_schema_version="1",raw_data={"private_capture":"never expose"})
            s.add(a); s.flush()
            s.add(AssessmentResult(assessment_id=a.id,organization_id=src.id,variable_code="ANGLE",
              label="Angle",value=17.5,unit="deg",origin=ResultOrigin.MEASURED))
            g=StudentDataSharingAuthorization(student_id=student.id,source_organization_id=src.id,
              recipient_organization_id=dst.id,status=SharingStatus.ACTIVE,purpose="Continuity",
              data_categories=["POSTURAL"],scope=SharingScope.READ_SUMMARY,
              authorized_by_user_id=u1.id,accepted_by_user_id=u2.id,consent_text_version="v1",
              granted_at=now-timedelta(minutes=1),expires_at=now+timedelta(days=5))
            s.add(g); s.commit()
            aid,did,uid,gid=a.id,dst.id,u2.id,g.id
        with engine.connect() as c:
            with c.begin():
                c.execute(text("SET LOCAL ROLE posture_share_test"))
                c.execute(text("SELECT set_config('app.user_id',:u,true)"),{"u":str(uid)})
                rows=c.execute(text("SELECT * FROM posture_shared_assessment_history(:a,:d)"),
                  {"a":str(aid),"d":str(did)}).mappings().all()
                assert len(rows)==1 and rows[0]["sharing_scope"]=="READ_SUMMARY"
                assert rows[0]["variable_code"] is None and rows[0]["result_value"] is None
                assert rows[0]["result_unit"] is None
                assert c.execute(text("SELECT count(*) FROM audit_events WHERE action='SHARED_ASSESSMENT_READ' AND resource_id=:a"),
                  {"a":str(aid)}).scalar_one()==1
        with engine.begin() as c:
            c.execute(text("UPDATE student_data_sharing_authorizations SET status='REVOKED',revoked_at=now() WHERE id=:g"),{"g":str(gid)})
        with engine.connect() as c:
            with c.begin():
                c.execute(text("SET LOCAL ROLE posture_share_test"))
                c.execute(text("SELECT set_config('app.user_id',:u,true)"),{"u":str(uid)})
                with pytest.raises(DBAPIError):
                    c.execute(text("SELECT * FROM posture_shared_assessment_history(:a,:d)"),
                      {"a":str(aid),"d":str(did)}).all()
    finally: engine.dispose()
