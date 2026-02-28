from datetime import datetime, timezone

from pydantic import BaseModel, Field, model_validator

from app.config.scoring import DEFAULT_RUBRIC


class SubscoreItem(BaseModel):
    dimension: str
    score: float = Field(ge=0, le=100)
    rationale: str = Field(min_length=1)


class ModelMetadata(BaseModel):
    model_name: str
    model_version: str
    prompt_version: str


class EvaluationTimestamps(BaseModel):
    created_at: datetime
    evaluated_at: datetime


class CanonicalEvaluationReport(BaseModel):
    evaluationId: str
    jobId: str
    overallScore: float = Field(ge=0, le=100)
    subscores: list[SubscoreItem]
    strengths: list[str]
    gaps: list[str]
    recommendations: list[str]
    confidence: float = Field(ge=0, le=1)
    modelMetadata: ModelMetadata
    timestamps: EvaluationTimestamps

    @model_validator(mode="after")
    def validate_subscore_dimensions(self) -> "CanonicalEvaluationReport":
        expected = {d.name for d in DEFAULT_RUBRIC.dimensions}
        actual = {item.dimension for item in self.subscores}
        if expected != actual:
            missing = sorted(expected - actual)
            unexpected = sorted(actual - expected)
            parts = []
            if missing:
                parts.append(f"missing: {missing}")
            if unexpected:
                parts.append(f"unexpected: {unexpected}")
            raise ValueError(f"Invalid subscore dimensions ({', '.join(parts)}).")
        return self


class ScorePreviewRequest(BaseModel):
    evaluation_id: str
    job_id: str
    dimension_scores: dict[str, float]
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1, default=0.75)
    model_name: str = "placeholder-model"
    model_version: str = "0.1.0"
    prompt_version: str = "0.1.0"

    @model_validator(mode="after")
    def validate_dimension_scores(self) -> "ScorePreviewRequest":
        expected = {d.name for d in DEFAULT_RUBRIC.dimensions}
        actual = set(self.dimension_scores.keys())
        if expected != actual:
            missing = sorted(expected - actual)
            unexpected = sorted(actual - expected)
            parts = []
            if missing:
                parts.append(f"missing: {missing}")
            if unexpected:
                parts.append(f"unexpected: {unexpected}")
            raise ValueError(f"Invalid dimension score map ({', '.join(parts)}).")

        invalid_values = [k for k, v in self.dimension_scores.items() if not (0 <= v <= 100)]
        if invalid_values:
            raise ValueError(f"Dimension scores must be 0..100, invalid: {invalid_values}")
        return self


def now_utc() -> datetime:
    return datetime.now(tz=timezone.utc)
