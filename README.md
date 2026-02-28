# Blitz Istanbul

AI Recruitment Screening Agent with Monad on-chain proof anchoring.

## Current status

Phase 1 bootstrap is implemented:

- Scoring rubric is encoded as typed configuration.
- Canonical evaluation report schema is defined and validated.
- Deterministic canonical JSON + `keccak256` hashing is implemented.
- Minimal FastAPI API is exposed for health checks and scoring preview.

Phase 2 foundation is implemented:

- PostgreSQL ORM models for `users`, `jobs`, `applications`, `evaluations`, `payments`, `audit_logs`.
- Persistence API for user/job/application/payment/evaluation lifecycle.
- Payment-gated evaluation job creation (`evaluation` cannot be queued without confirmed payment).

## Quick start

1. Create virtual environment and activate it.
2. Install dependencies from `backend/pyproject.toml`.
3. Configure `backend/.env` from `backend/.env.example`.
4. Run:

```bash
uvicorn app.main:app --reload
```

from the `backend/` directory.
