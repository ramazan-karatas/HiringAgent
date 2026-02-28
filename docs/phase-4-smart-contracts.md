# Phase 4 Smart Contracts

Implemented contracts and tests under `contracts/`.

## Contracts

- `EvaluationPayment.sol`
  - `payForEvaluation(uint256 jobId, bytes32 evalId) payable`
  - `isPaid(bytes32 evalId) view returns (bool)`
  - `setEvaluationPrice(uint256 price) onlyOwner`
  - Emits `PaymentReceived(...)`
- `EvaluationRegistry.sol`
  - `commitEvaluation(bytes32 evalId, bytes32 applicantCommitment, uint8 scoreBucket, bytes32 summaryHash, bytes32 modelVersionHash)`
  - `getEvaluation(bytes32 evalId)`
  - Emits `EvaluationCommitted(...)`
  - Prevents duplicate commit per `evalId`

## Tests

- `test/EvaluationPayment.test.js`
- `test/EvaluationRegistry.test.js`

## Run locally

```bash
cd contracts
npm install
npm run compile
npm test
```

## Deploy to Monad testnet

1. Copy `.env.example` to `.env`
2. Set:
   - `MONAD_TESTNET_RPC_URL`
   - `DEPLOYER_PRIVATE_KEY`
   - `EVALUATION_PRICE_WEI`
3. Deploy:

```bash
npm run deploy:monad:testnet
```
