from fastapi import APIRouter

from app.config.scoring import DEFAULT_RUBRIC
from app.models.evaluation import ScorePreviewRequest
from app.services.canonicalization import hash_report
from app.services.scoring import build_canonical_report

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/v1/scoring/rubric")
def get_rubric() -> dict:
    return DEFAULT_RUBRIC.model_dump()


@router.post("/v1/evaluations/preview")
def preview_evaluation(payload: ScorePreviewRequest) -> dict:
    report = build_canonical_report(payload)
    summary_hash = hash_report(report)
    return {
        "report": report.model_dump(mode="json"),
        "summaryHash": summary_hash,
    }
