# Phase 3 AI Engine (Deterministic Scaffold)

Implemented a deterministic, explainable evaluation engine to enable end-to-end processing before LLM integration.

## Added components

- `backend/app/services/text_parser.py`
  - Normalization and tokenization
  - Years-of-experience extraction
  - Skill/responsibility/education/language/constraint signal extraction
- `backend/app/services/phase3_engine.py`
  - Subscore generation for all rubric dimensions
  - Weighted overall score
  - Strengths/gaps/recommendations
  - Confidence score
  - Canonical report generation

## API workflow extension

- New endpoint:
  - `POST /v1/evaluations/{evaluation_id}/run`
- Behavior:
  - Requires payment status `confirmed`
  - Requires evaluation status `queued` or `processing`
  - Uses job description + CV text to compute report
  - Persists:
    - `overall_score`
    - `summary_hash`
    - `report_payload`
    - `report_storage_url`
    - status `completed`

## Persistence changes

- `applications.cv_text` added
- `evaluations.report_payload` added
