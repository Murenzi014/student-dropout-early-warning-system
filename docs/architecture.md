# Architecture overview

The application follows a Flask-blueprint architecture with a clear separation between presentation, service logic, and persistence.

## Layers

### Presentation

Jinja templates under `templates/` render HTML pages using a reusable `base.html` shell and Tailwind CSS classes.

### Routing

Each business area has a dedicated module in `routes/` and is registered through `register_blueprints()`.

### Service layer

The `services/` package provides reusable logic for dashboard metrics, risk predictions, alerts, interventions, analytics, and audit records. The current implementation includes demonstration data and placeholder API responses.

### Persistence

The application is configured for SQLAlchemy and Postgres-compatible URLs, with SQLite as a temporary local fallback when no database is configured.

### ML boundary

`services/prediction_service.py` is structured for a trained model and preprocessing pipeline, but no production artifact is included in this version.

## Security notes

Role checks and authorization remain server-side. Frontend labels are not trusted as an authorization mechanism.
