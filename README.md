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

Phase 3 deterministic engine scaffold is implemented:

- CV/JD parsing and deterministic explainable scoring.
- Runnable evaluation endpoint that completes queued jobs.
- Canonical report hash persisted with full report payload.

Phase 4 smart contracts are implemented:

- `contracts/contracts/EvaluationPayment.sol`
- `contracts/contracts/EvaluationRegistry.sol`
- Hardhat tests and deploy script for Monad testnet.

Phase 5 backend-chain integration scaffold is implemented:

- Monad RPC client in backend (`isPaid` and `commitEvaluation` flows).
- Optional on-chain payment enforcement for evaluation queue/run.
- Optional on-chain proof commit after evaluation completion.

## Quick start

1. Create virtual environment and activate it.
2. Install dependencies from `backend/pyproject.toml`.
3. Configure `backend/.env` from `backend/.env.example`.
4. Run:

```bash
uvicorn app.main:app --reload
```

from the `backend/` directory.

## Local database

Default local mode uses SQLite:

- `DATABASE_URL=sqlite:///./blitz_istanbul.db`
- Tables are created automatically on app startup.

PostgreSQL remains supported by setting a PostgreSQL `DATABASE_URL` and installing optional deps:

```bash
pip install -e .[postgres]
```
