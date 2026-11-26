# Database guide

This directory contains the proposed PostgreSQL schema and fictional seed SQL. The running local MVP currently uses its SQLAlchemy models with SQLite; these files are not yet a migration for that runtime schema.

## Files

- `schema.sql` — authoritative baseline schema for all major entities.
- `seed_development.sql` — fictional demonstration data for local development only.

## Principles

- Keep development seed data clearly separate from production data.
- Use migration tooling when real database deployment is configured.
- Do not insert real student records into the development database.
