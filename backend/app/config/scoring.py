from pydantic import BaseModel, Field


class ScoringDimension(BaseModel):
    name: str
    weight: float = Field(gt=0, le=1)
    signals: list[str]


class ScoringRubric(BaseModel):
    dimensions: list[ScoringDimension]

    def weight_sum(self) -> float:
        return sum(dimension.weight for dimension in self.dimensions)

    def validate_weights(self) -> None:
        total = self.weight_sum()
        if abs(total - 1.0) > 1e-9:
            raise ValueError(f"Scoring weights must sum to 1.0, got {total}.")


DEFAULT_RUBRIC = ScoringRubric(
    dimensions=[
        ScoringDimension(
            name="Skills Match",
            weight=0.35,
            signals=["technical skills", "tools", "certifications"],
        ),
        ScoringDimension(
            name="Experience Alignment",
            weight=0.30,
            signals=["years of experience", "industry similarity", "role match"],
        ),
        ScoringDimension(
            name="Responsibility Overlap",
            weight=0.20,
            signals=["project ownership", "leadership", "deliverables"],
        ),
        ScoringDimension(
            name="Education & Language",
            weight=0.10,
            signals=["degree relevance", "language proficiency"],
        ),
        ScoringDimension(
            name="Constraints Compatibility",
            weight=0.05,
            signals=["location", "remote/onsite fit"],
        ),
    ]
)

DEFAULT_RUBRIC.validate_weights()
