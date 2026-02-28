# Phase 1 Foundation

This first implementation step covers:

- Evaluation scoring rubric formalization
- Canonical report schema formalization
- Deterministic report canonicalization and `keccak256` hashing
- Minimal backend API surface for validation

## Implemented contracts

- Rubric source of truth:
  - `backend/app/config/scoring.py`
- Canonical report schema:
  - `backend/app/models/evaluation.py`
- Deterministic hash generation:
  - `backend/app/services/canonicalization.py`
- API entrypoints:
  - `GET /health`
  - `GET /v1/scoring/rubric`
  - `POST /v1/evaluations/preview`

## Why this first

The project requires payment-gated, explainable evaluations with on-chain proof.
Before payment and chain integration, we need deterministic off-chain semantics:

- how score is computed,
- what report fields exist,
- how hash is derived.

These are now fixed in code and testable.
