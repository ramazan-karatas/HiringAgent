from app.models.evaluation import (
    CanonicalEvaluationReport,
    EvaluationTimestamps,
    ModelMetadata,
    SubscoreItem,
    now_utc,
)
from app.services.text_parser import parse_document


def clamp_score(value: float) -> float:
    return max(0.0, min(100.0, round(value, 2)))


def percentage_overlap(candidate: set[str], target: set[str]) -> float:
    if not target:
        return 50.0
    return (len(candidate & target) / len(target)) * 100.0


def compute_deterministic_report(
    *,
    evaluation_id: str,
    job_id: str,
    cv_text: str,
    jd_text: str,
    model_name: str = "deterministic-rule-engine",
    model_version: str = "0.1.0",
    prompt_version: str = "rules.v1",
) -> CanonicalEvaluationReport:
    cv = parse_document(cv_text)
    jd = parse_document(jd_text)

    skills_score = clamp_score(percentage_overlap(cv.technical_skills, jd.technical_skills))
    years_ratio = 100.0
    if jd.years_experience > 0:
        years_ratio = min(1.0, cv.years_experience / max(jd.years_experience, 1)) * 100.0
    experience_score = clamp_score((0.6 * years_ratio) + (0.4 * skills_score))
    responsibility_score = clamp_score(
        percentage_overlap(cv.responsibility_signals, jd.responsibility_signals)
    )
    education_language_score = clamp_score(
        (percentage_overlap(cv.education_signals, jd.education_signals) * 0.6)
        + (percentage_overlap(cv.language_signals, jd.language_signals) * 0.4)
    )
    constraints_score = clamp_score(percentage_overlap(cv.constraint_signals, jd.constraint_signals))

    weighted = (
        skills_score * 0.35
        + experience_score * 0.30
        + responsibility_score * 0.20
        + education_language_score * 0.10
        + constraints_score * 0.05
    )
    overall_score = clamp_score(weighted)

    common_skills = sorted(cv.technical_skills & jd.technical_skills)
    missing_skills = sorted(jd.technical_skills - cv.technical_skills)
    strengths = [f"Matched skills: {', '.join(common_skills)}"] if common_skills else ["General fit signals detected"]
    gaps = [f"Missing target skills: {', '.join(missing_skills)}"] if missing_skills else ["No major explicit skill gaps detected"]

    recommendations: list[str] = []
    if missing_skills:
        recommendations.append(f"Build projects showcasing: {', '.join(missing_skills[:5])}")
    if cv.years_experience < jd.years_experience and jd.years_experience > 0:
        recommendations.append(
            f"Target roles closer to {cv.years_experience}+ years while building experience for {jd.years_experience}+ requirements"
        )
    if not recommendations:
        recommendations.append("Tailor CV bullets to job responsibilities with measurable outcomes")

    confidence = 0.65 + (min(len(jd.technical_skills), 10) / 100)
    confidence = round(min(confidence, 0.9), 2)

    subscores = [
        SubscoreItem(
            dimension="Skills Match",
            score=skills_score,
            rationale="Overlap of explicit technical skills between CV and job description.",
        ),
        SubscoreItem(
            dimension="Experience Alignment",
            score=experience_score,
            rationale="Estimated from years-of-experience alignment and skill overlap.",
        ),
        SubscoreItem(
            dimension="Responsibility Overlap",
            score=responsibility_score,
            rationale="Keyword match on ownership, leadership, and delivery signals.",
        ),
        SubscoreItem(
            dimension="Education & Language",
            score=education_language_score,
            rationale="Match on education and language indicators.",
        ),
        SubscoreItem(
            dimension="Constraints Compatibility",
            score=constraints_score,
            rationale="Match on location and remote/onsite constraints.",
        ),
    ]

    now = now_utc()
    return CanonicalEvaluationReport(
        evaluationId=evaluation_id,
        jobId=job_id,
        overallScore=overall_score,
        subscores=subscores,
        strengths=strengths,
        gaps=gaps,
        recommendations=recommendations,
        confidence=confidence,
        modelMetadata=ModelMetadata(
            model_name=model_name,
            model_version=model_version,
            prompt_version=prompt_version,
        ),
        timestamps=EvaluationTimestamps(
            created_at=now,
            evaluated_at=now,
        ),
    )
