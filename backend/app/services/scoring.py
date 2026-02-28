from app.config.scoring import DEFAULT_RUBRIC
from app.models.evaluation import (
    CanonicalEvaluationReport,
    EvaluationTimestamps,
    ModelMetadata,
    ScorePreviewRequest,
    SubscoreItem,
    now_utc,
)


def compute_overall_score(dimension_scores: dict[str, float]) -> float:
    score = 0.0
    for dimension in DEFAULT_RUBRIC.dimensions:
        score += dimension_scores[dimension.name] * dimension.weight
    return round(score, 2)


def build_canonical_report(payload: ScorePreviewRequest) -> CanonicalEvaluationReport:
    overall_score = compute_overall_score(payload.dimension_scores)

    subscores = [
        SubscoreItem(
            dimension=dimension.name,
            score=payload.dimension_scores[dimension.name],
            rationale=f"Computed from configured signals: {', '.join(dimension.signals)}",
        )
        for dimension in DEFAULT_RUBRIC.dimensions
    ]

    timestamp = now_utc()
    report = CanonicalEvaluationReport(
        evaluationId=payload.evaluation_id,
        jobId=payload.job_id,
        overallScore=overall_score,
        subscores=subscores,
        strengths=payload.strengths,
        gaps=payload.gaps,
        recommendations=payload.recommendations,
        confidence=payload.confidence,
        modelMetadata=ModelMetadata(
            model_name=payload.model_name,
            model_version=payload.model_version,
            prompt_version=payload.prompt_version,
        ),
        timestamps=EvaluationTimestamps(
            created_at=timestamp,
            evaluated_at=timestamp,
        ),
    )
    return report
