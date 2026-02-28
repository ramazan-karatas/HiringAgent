from eth_hash.auto import keccak
from eth_typing import HexStr
from hexbytes import HexBytes
from web3 import Web3
from web3.contract.contract import Contract

from app.blockchain.abis import PAYMENT_ABI, REGISTRY_ABI
from app.core.settings import Settings


def to_bytes32(value: str) -> bytes:
    normalized = value.strip()
    if normalized.startswith("0x") and len(normalized) == 66:
        return HexBytes(normalized)
    return keccak(normalized.encode("utf-8"))


def to_bytes32_hex(value: str) -> str:
    if value.startswith("0x") and len(value) == 66:
        return value
    return f"0x{to_bytes32(value).hex()}"


def clamp_score_bucket(score: float | int) -> int:
    return max(0, min(100, int(round(float(score)))))


class MonadClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._w3: Web3 | None = None
        self._payment: Contract | None = None
        self._registry: Contract | None = None

    @property
    def enabled(self) -> bool:
        return bool(
            self.settings.monad_rpc_url
            and self.settings.monad_payment_contract_address
            and self.settings.monad_registry_contract_address
        )

    @property
    def can_commit(self) -> bool:
        return self.enabled and bool(self.settings.monad_backend_private_key)

    def _w3_client(self) -> Web3:
        if self._w3 is None:
            self._w3 = Web3(Web3.HTTPProvider(self.settings.monad_rpc_url))
        return self._w3

    def _payment_contract(self) -> Contract:
        if self._payment is None:
            w3 = self._w3_client()
            self._payment = w3.eth.contract(
                address=Web3.to_checksum_address(self.settings.monad_payment_contract_address),
                abi=PAYMENT_ABI,
            )
        return self._payment

    def _registry_contract(self) -> Contract:
        if self._registry is None:
            w3 = self._w3_client()
            self._registry = w3.eth.contract(
                address=Web3.to_checksum_address(self.settings.monad_registry_contract_address),
                abi=REGISTRY_ABI,
            )
        return self._registry

    def is_paid(self, eval_id: str) -> bool:
        if not self.enabled:
            raise RuntimeError("Monad client not configured.")
        payment_contract = self._payment_contract()
        return bool(payment_contract.functions.isPaid(to_bytes32(eval_id)).call())

    def commit_evaluation(
        self,
        *,
        eval_id: str,
        applicant_commitment: str,
        score_bucket: int,
        summary_hash: str,
        model_version_hash: str,
    ) -> str:
        if not self.can_commit:
            raise RuntimeError("Monad commit is not configured (missing private key or addresses).")

        w3 = self._w3_client()
        account = w3.eth.account.from_key(self.settings.monad_backend_private_key)
        contract = self._registry_contract()

        chain_id = self.settings.monad_chain_id or w3.eth.chain_id
        nonce = w3.eth.get_transaction_count(account.address)
        function_call = contract.functions.commitEvaluation(
            to_bytes32(eval_id),
            to_bytes32(applicant_commitment),
            int(score_bucket),
            HexBytes(summary_hash),
            HexBytes(model_version_hash),
        )
        gas_estimate = function_call.estimate_gas({"from": account.address})
        tx = function_call.build_transaction(
            {
                "from": account.address,
                "chainId": chain_id,
                "nonce": nonce,
                "gas": int(gas_estimate * 1.2),
                "gasPrice": w3.eth.gas_price,
            }
        )
        signed = account.sign_transaction(tx)
        tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        if receipt.status != 1:
            raise RuntimeError("On-chain commit transaction failed.")
        return HexStr(tx_hash.hex())
