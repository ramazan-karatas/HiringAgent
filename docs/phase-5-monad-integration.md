# Phase 5 Monad Integration

Implemented backend integration scaffolding for Monad RPC and contract interaction.

## Added components

- `backend/app/blockchain/abis.py`
  - Minimal ABIs for:
    - `EvaluationPayment.isPaid(bytes32)`
    - `EvaluationRegistry.commitEvaluation(...)`
- `backend/app/blockchain/monad_client.py`
  - `is_paid(eval_id)`
  - `commit_evaluation(...)`
  - deterministic `eval_id` -> `bytes32` conversion helper

## Environment variables

Set in `backend/.env`:

- `MONAD_RPC_URL`
- `MONAD_CHAIN_ID`
- `MONAD_PAYMENT_CONTRACT_ADDRESS`
- `MONAD_REGISTRY_CONTRACT_ADDRESS`
- `MONAD_BACKEND_PRIVATE_KEY`
- `MONAD_ENFORCE_ONCHAIN_PAYMENT`
- `MONAD_COMMIT_ENABLED`

## API changes

- New endpoint:
  - `POST /v1/payments/verify-onchain`
  - Verifies `isPaid(evalId)` on Monad and upserts `payments` table as confirmed.

- Existing endpoints:
  - `POST /v1/evaluations/jobs`
  - `POST /v1/evaluations/{evaluation_id}/run`
  - now optionally enforce on-chain payment when `MONAD_ENFORCE_ONCHAIN_PAYMENT=true`

- `run` endpoint now optionally commits proof on-chain when `MONAD_COMMIT_ENABLED=true`.
  - Persists transaction hash to `evaluations.onchain_commit_tx_hash`.

## Notes

- For local development, keep both toggles as `false`.
- For testnet integration:
  - set both toggles `true`
  - use backend signer key that owns `EvaluationRegistry` contract.
