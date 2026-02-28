from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.db.models import EvaluationStatus, PaymentStatus


class UserCreateRequest(BaseModel):
    email: EmailStr
    wallet_address: str | None = None
    full_name: str | None = None


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    wallet_address: str | None
    full_name: str | None
    created_at: datetime


class JobCreateRequest(BaseModel):
    recruiter_user_id: str
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=20)
    location: str | None = None
    employment_type: str | None = None


class JobResponse(BaseModel):
    id: str
    recruiter_user_id: str
    title: str
    description: str
    location: str | None
    employment_type: str | None
    created_at: datetime


class ApplicationCreateRequest(BaseModel):
    job_id: str
    applicant_user_id: str
    cv_file_url: str
    cv_file_hash: str | None = None
    cv_text: str | None = None


class ApplicationResponse(BaseModel):
    id: str
    job_id: str
    applicant_user_id: str
    cv_file_url: str
    cv_file_hash: str | None
    cv_text: str | None
    created_at: datetime


class PaymentConfirmRequest(BaseModel):
    eval_id: str
    payer_user_id: str
    amount_wei: int = Field(gt=0)
    tx_hash: str
    chain_id: int
    metadata: dict = Field(default_factory=dict)


class PaymentVerifyOnchainRequest(BaseModel):
    eval_id: str
    payer_user_id: str
    tx_hash: str | None = None
    amount_wei: int = Field(default=0, ge=0)
    chain_id: int | None = None
    metadata: dict = Field(default_factory=dict)


class PaymentResponse(BaseModel):
    id: str
    eval_id: str
    payer_user_id: str
    amount_wei: int
    tx_hash: str | None
    status: PaymentStatus
    chain_id: int | None
    metadata: dict
    created_at: datetime
    confirmed_at: datetime | None


class EvaluationJobCreateRequest(BaseModel):
    eval_id: str
    application_id: str
    requested_by_user_id: str | None = None


class EvaluationResponse(BaseModel):
    id: str
    application_id: str
    job_id: str
    applicant_user_id: str
    status: EvaluationStatus
    overall_score: float | None
    summary_hash: str | None
    onchain_commit_tx_hash: str | None
    report_storage_url: str | None
    report_payload: dict | None
    created_at: datetime
    updated_at: datetime


class EvaluationRunRequest(BaseModel):
    cv_text: str | None = None
    model_name: str = "deterministic-rule-engine"
    model_version: str = "0.1.0"
    prompt_version: str = "rules.v1"
