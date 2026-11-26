# API contracts

## Dashboard

- GET /api/dashboard
  - Returns totals, risk distribution, trends, recent alerts, recent predictions, and intervention summary data.

## Students

- GET /api/students
- GET /api/students/<student_id>
- POST /api/students
- PUT /api/students/<student_id>

## Academic records

- GET /api/academic-records

## Predictions

- GET /api/predictions
- POST /api/predictions

## Alerts

- GET /api/alerts
- PATCH /api/alerts/<alert_id>

## Interventions

- GET /api/interventions
- POST /api/interventions
- PUT /api/interventions/<intervention_id>

## Reports

- GET /api/reports

## Users

- GET /api/users

## Profile

- GET /api/profile

## Response format

All JSON responses follow the shape:

```json
{
  "success": true,
  "data": {},
  "message": "Optional status message"
}
```

Error responses use the same contract with `success: false` and an explanatory `error` message.
