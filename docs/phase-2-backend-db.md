# Phase 2 Backend & DB Foundation

Implemented SQLAlchemy-backed persistence and evaluation job APIs.

## Database tables

- `users`
- `jobs`
- `applications`
- `evaluations`
- `payments`
- `audit_logs`

Defined in `backend/app/db/models.py`.

Default runtime uses SQLite for local development. PostgreSQL is supported via `DATABASE_URL`.

## API endpoints

- `POST /v1/users`
- `POST /v1/jobs`
- `POST /v1/applications`
- `POST /v1/payments/confirm`
- `POST /v1/evaluations/jobs`
- `GET /v1/evaluations/{evaluation_id}`

## Payment gating

`POST /v1/evaluations/jobs` enforces payment confirmation:

- Looks up `payments.eval_id`.
- Requires `status == confirmed`.
- Rejects with `402` if payment is not confirmed.

This enforces the MVP rule: evaluation cannot run without payment.
