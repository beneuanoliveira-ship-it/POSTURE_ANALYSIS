# API authentication and deployment

The API accepts bearer access tokens issued by an OpenID Connect provider. It validates the JWT signature against the configured JWKS endpoint and checks issuer, audience, expiry and required claims. The internal `users.id` is resolved only by the server from the pair `(iss, sub)`; clients must never send an internal user ID to identify the acting person.

## Required configuration

Copy `.env.example` to `.env` for local development and set:

- `DATABASE_URL`: PostgreSQL connection string using the Psycopg 3 driver.
- `OIDC_ISSUER`: exact issuer value expected in the token's `iss` claim.
- `OIDC_AUDIENCE`: expected API audience in `aud`.
- `OIDC_JWKS_URL`: HTTPS JWKS endpoint published by the identity provider.

Do not commit secrets, signing keys, database passwords, or real access tokens. Provision an identity-provider application with the API audience and register each user in the application database using the provider issuer and immutable subject. Email alone is not an identity key.

## Database execution privilege

The shared-history SQL function revokes execution from `PUBLIC`. Its `SECURITY DEFINER` owner is security-critical: the function reads tables protected by forced RLS, so in production it must be owned by a dedicated non-login role with `BYPASSRLS`, not by the runtime API role and not by an unrestricted application login. Have the database administrator provision the role and narrow grants before deployment. For example:

```sql
CREATE ROLE posture_share_reader NOLOGIN BYPASSRLS;
GRANT USAGE, CREATE ON SCHEMA public TO posture_share_reader;
GRANT SELECT ON TABLE public.assessments, public.assessment_results,
  public.organization_memberships, public.student_organization_links,
  public.student_data_sharing_authorizations TO posture_share_reader;
GRANT INSERT ON TABLE public.audit_events TO posture_share_reader;
GRANT EXECUTE ON FUNCTION public.posture_current_user_id() TO posture_share_reader;
GRANT posture_share_reader TO migration_owner;
ALTER FUNCTION public.posture_shared_assessment_history(uuid, uuid)
  OWNER TO posture_share_reader;
```

Replace `migration_owner` with the controlled migration principal. The DBA must verify that the role can be provisioned under the managed PostgreSQL provider's privilege model. Do not grant `BYPASSRLS` to the API runtime role. The runtime role receives only the function execution grant below and the minimum CRUD permissions required by its API workflows.

After the owner is configured, grant only the runtime backend role permission to call the function:

```sql
GRANT EXECUTE ON FUNCTION public.posture_shared_assessment_history(uuid, uuid) TO posture_api;
```

Replace `posture_api` with the actual role name. Do not grant this function to anonymous or general application roles. The deployment owner must retain migration privileges; the runtime API role should not own tables or migrations. Review all table grants and RLS policies before connecting a persistent environment.

## Routes

- `GET /health` — liveness probe; confirms that the API process is responding, not that dependencies are available.
- `GET /ready` — readiness probe; returns `503` when OIDC/database configuration is incomplete or PostgreSQL cannot answer `SELECT 1`.
- `POST /v1/sharing/invitations` — create a consent invitation.
- `POST /v1/sharing/{authorization_id}/confirm` — student/representative confirmation after identity verification is provisioned.
- `POST /v1/sharing/{authorization_id}/accept` — recipient organization acceptance.
- `POST /v1/sharing/{authorization_id}/revoke` — revoke authorization.
- `GET /v1/shared-history/{assessment_id}?recipient_organization_id=... ` — read only the consent-authorized projection; raw assessment payloads are not returned.

All routes except health require a valid OIDC bearer token. Authorization checks remain server-side and the database read function performs its own checks and audit logging.

## Production checklist

This API is not production-ready until a real OIDC provider and secrets manager are configured, the dedicated database role and grants are applied, migrations are reviewed and run against a managed PostgreSQL instance, end-to-end tests cover multiple users and organizations, and LGPD/security controls (TLS, backups, retention, incident response, audit access, and private storage) are verified. The static GitHub Pages site does not host this API.
