# Security notes

## Key principles

- Do not trust browser-supplied roles.
- Keep the Supabase service-role key on the server only.
- Use RLS policies for any direct client access.
- Log important actions with a limited metadata payload.
- Use HTTPS in production.

## Data handling

- Store only non-sensitive metadata in `audit_logs`.
- Do not embed credentials or secrets in frontend JavaScript.
- Validate inputs on the server before persistence.
- Use CSRF protection for server-side cookie-based state changes.

## Supabase Auth integration status and contract

`SUPABASE_AUTH_MODE` defaults to `local`. Supabase mode currently fails during app startup rather than silently accepting local passwords; it must remain disabled until the Auth integration is implemented and tested.

For that integration, ordinary password authentication must use Supabase Auth with the publishable key (or legacy anon key), never the service-role key. After sign-in, validate the access token with the Supabase Auth `get_user(access_token)` endpoint over HTTPS, and require its returned Auth UUID to match both the sign-in identity and the exact `User.supabase_auth_id` mapping. Also require a verified email and an active local user before calling Flask-Login. Do not trust decoded JWT claims without validation, and do not store Supabase access or refresh tokens in the Flask session.

The local SQLAlchemy `User.role` is the single trusted authorization source for this integration stage. `profiles.role` is only a protected mirror: it must be written by trusted provisioning/admin code, never accepted from browser input or Auth user metadata, and kept equal to `User.role`. Reject a mapped account if the protected profile and local roles disagree. Role checks continue to use the local role.

## Production requirements

Local staff routes require authentication. Student writes are limited to Registrar and Administrator roles; user management and settings are Administrator-only. Public registration is disabled by default. Production startup requires an explicit `SECRET_KEY`, and production session cookies require HTTPS.

This is not a production security approval. A live deployment still needs institution-reviewed role policy, PostgreSQL migrations, Supabase RLS, email verification and password reset, rate limits, audit retention, backup/recovery, and deployment hardening. Any Supabase secret previously shared in chat or stored in an unignored file must be revoked and rotated.
