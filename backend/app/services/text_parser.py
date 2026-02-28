import re
from dataclasses import dataclass

from app.config.skill_taxonomy import (
    CONSTRAINT_KEYWORDS,
    EDUCATION_KEYWORDS,
    LANGUAGE_KEYWORDS,
    RESPONSIBILITY_KEYWORDS,
    TECHNICAL_SKILLS,
)


WORD_RE = re.compile(r"[a-z0-9\.\+#]+")
YEARS_RE = re.compile(r"(\d+)\s*\+?\s*(?:years|yrs)")


def normalize_text(value: str) -> str:
    return value.lower().strip()


def tokenize(value: str) -> set[str]:
    return set(WORD_RE.findall(normalize_text(value)))


def extract_years_experience(value: str) -> int:
    normalized = normalize_text(value)
    matches = YEARS_RE.findall(normalized)
    if not matches:
        return 0
    return max(int(m) for m in matches)


def extract_phrases(value: str, candidates: set[str]) -> set[str]:
    normalized = normalize_text(value)
    found: set[str] = set()
    for phrase in candidates:
        if " " in phrase or "." in phrase:
            if phrase in normalized:
                found.add(phrase)
    return found


@dataclass
class ParsedDocument:
    technical_skills: set[str]
    responsibility_signals: set[str]
    education_signals: set[str]
    language_signals: set[str]
    constraint_signals: set[str]
    years_experience: int


def parse_document(value: str) -> ParsedDocument:
    tokens = tokenize(value)

    technical = {skill for skill in TECHNICAL_SKILLS if skill in tokens}
    technical |= extract_phrases(value, {s for s in TECHNICAL_SKILLS if (" " in s or "." in s)})

    responsibilities = {k for k in RESPONSIBILITY_KEYWORDS if k in tokens}
    education = {k for k in EDUCATION_KEYWORDS if k in tokens}
    education |= extract_phrases(value, {k for k in EDUCATION_KEYWORDS if " " in k})
    languages = {k for k in LANGUAGE_KEYWORDS if k in tokens}
    constraints = {k for k in CONSTRAINT_KEYWORDS if k in tokens}

    return ParsedDocument(
        technical_skills=technical,
        responsibility_signals=responsibilities,
        education_signals=education,
        language_signals=languages,
        constraint_signals=constraints,
        years_experience=extract_years_experience(value),
    )
