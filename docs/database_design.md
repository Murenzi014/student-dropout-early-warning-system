# Database design

The application is designed around a Postgres-compatible schema that can be implemented in Supabase as the authoritative production store.

## Core entities

- `profiles` — authenticated user profile metadata
- `students` — student enrollment and program metadata
- `programmes` — normalized programme catalog
- `academic_periods` — academic terms
- `academic_records` — academic performance signals
- `dataset_versions` — approved training datasets
- `model_versions` — model metadata and artifact references
- `predictions` — stored model output history
- `risk_threshold_configurations` — threshold policy
- `alerts` — review cases
- `intervention_types` — support offerings
- `interventions` — student support plans
- `intervention_status_history` — progress tracking
- `notifications` — in-app notifications
- `system_settings` — non-secret configuration
- `audit_logs` — security and operational actions

## Relationships

The schema uses UUID primary keys and foreign keys to ensure referential integrity. Predictions are linked to students and model versions. Alerts are linked to a prediction and a student. Interventions reference a student and optionally an alert and intervention type.

## Indexing and constraints

- Unique student identifiers and programme codes
- Check constraints for risk level and probability values
- Foreign keys and timestamp columns
- Indexed columns on `student_id`, `programme_id`, `risk_level`, `prediction_timestamp`, and `status`

## Production note

This project includes the authoritative SQL definition in `database/schema.sql` and a development seed script in `database/seed_development.sql`. Actual Supabase deployment must use the same schema and policy set.
