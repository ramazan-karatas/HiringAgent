import json
from typing import Any

from eth_hash.auto import keccak

from app.models.evaluation import CanonicalEvaluationReport


def canonical_json(value: dict[str, Any]) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def hash_report(report: CanonicalEvaluationReport) -> str:
    payload = report.model_dump(mode="json")
    canonical_payload = canonical_json(payload)
    digest = keccak(canonical_payload.encode("utf-8")).hex()
    return f"0x{digest}"
