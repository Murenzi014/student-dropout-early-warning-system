# Migrations

The local SQLAlchemy schema is managed using Flask-Migrate (Alembic).

The current revision, `20261113_01`, adds a nullable, uniquely indexed UUID mapping (`supabase_auth_id`) to the existing `user` table. Existing SQLite user records and integer IDs are intended to be preserved.

**Important:** The existing development SQLite database was created without Alembic migration history. Do not run `flask db upgrade` or `flask db downgrade` against it until its migration baseline and database state have been reviewed and approved.

Before applying any migration:
1. Back up the database.
2. Review the migration script and the current database schema.
3. Confirm the migration history and target database.
4. Apply the migration only after approval.
5. Verify the resulting schema and existing records.

This revision is intended to change only the Flask application's local SQLAlchemy schema. It does not migrate or alter `database/schema.sql` or the Supabase/PostgreSQL schema.
