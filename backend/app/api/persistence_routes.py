from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.blockchain.monad_client import MonadClient, clamp_score_bucket, to_bytes32_hex
from app.core.settings import get_settings
from app.db.models import Application, AuditLog, Evaluation, EvaluationStatus, Job, Payment, PaymentStatus, User
from app.db.session import get_db
from app.models.api import (
    ApplicationCreateRequest,
    ApplicationResponse,
    EvaluationJobCreateRequest,
    EvaluationRunRequest,
    EvaluationResponse,
    JobCreateRequest,
    JobResponse,
    PaymentConfirmRequest,
    PaymentResponse,
    PaymentVerifyOnchainRequest,
    UserCreateRequest,
    UserResponse,
)
from app.services.canonicalization import hash_report
from app.services.phase3_engine import compute_deterministic_report

router = APIRouter(prefix="/v1", tags=["persistence"])
settings = get_settings()
monad_client = MonadClient(settings)


def write_audit_log(
    db: Session,
    *,
    actor_user_id: str | None,
    entity_type: str,
    entity_id: str,
    action: str,
    details: dict,
) -> None:
    log = AuditLog(
        actor_user_id=actor_user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        details=details,
    )
    db.add(log)


def enforce_onchain_payment_if_enabled(db: Session, *, eval_id: str, payer_user_id: str) -> None:
    if not settings.monad_enforce_onchain_payment:
        return
    if not monad_client.enabled:
        raise HTTPException(status_code=500, detail="On-chain payment enforcement enabled but Monad is not configured.")

    try:
        is_paid = monad_client.is_paid(eval_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to verify Monad payment status: {exc}") from exc

    if not is_paid:
        raise HTTPException(status_code=402, detail="On-chain payment is not confirmed for this evaluation.")

    payment = db.scalar(select(Payment).where(Payment.eval_id == eval_id))
    if payment is None:
        payment = Payment(
            eval_id=eval_id,
            payer_user_id=payer_user_id,
            amount_wei=0,
            tx_hash=None,
            chain_id=settings.monad_chain_id,
            status=PaymentStatus.confirmed,
            payment_metadata={
                "source": "onchain_isPaid",
                "eval_id_bytes32": to_bytes32_hex(eval_id),
            },
            confirmed_at=datetime.now(tz=timezone.utc),
        )
        db.add(payment)
    else:
        payment.status = PaymentStatus.confirmed
        payment.chain_id = payment.chain_id or settings.monad_chain_id
        payment.payment_metadata = {
            **(payment.payment_metadata or {}),
            "source": "onchain_isPaid",
            "eval_id_bytes32": to_bytes32_hex(eval_id),
        }
        payment.confirmed_at = payment.confirmed_at or datetime.now(tz=timezone.utc)
    db.commit()


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreateRequest, db: Session = Depends(get_db)) -> UserResponse:
    user = User(
        email=payload.email,
        wallet_address=payload.wallet_address,
        full_name=payload.full_name,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="User email already exists.") from exc
    db.refresh(user)

    write_audit_log(
        db,
        actor_user_id=user.id,
        entity_type="user",
        entity_id=user.id,
        action="created",
        details={"email": user.email},
    )
    db.commit()

    return UserResponse(
        id=user.id,
        email=user.email,
        wallet_address=user.wallet_address,
        full_name=user.full_name,
        created_at=user.created_at,
    )


@router.post("/jobs", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(payload: JobCreateRequest, db: Session = Depends(get_db)) -> JobResponse:
    recruiter = db.scalar(select(User).where(User.id == payload.recruiter_user_id))
    if recruiter is None:
        raise HTTPException(status_code=404, detail="Recruiter user not found.")

    job = Job(
        recruiter_user_id=payload.recruiter_user_id,
        title=payload.title,
        description=payload.description,
        location=payload.location,
        employment_type=payload.employment_type,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    write_audit_log(
        db,
        actor_user_id=payload.recruiter_user_id,
        entity_type="job",
        entity_id=job.id,
        action="created",
        details={"title": job.title},
    )
    db.commit()

    return JobResponse(
        id=job.id,
        recruiter_user_id=job.recruiter_user_id,
        title=job.title,
        description=job.description,
        location=job.location,
        employment_type=job.employment_type,
        created_at=job.created_at,
    )


@router.post("/applications", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_application(payload: ApplicationCreateRequest, db: Session = Depends(get_db)) -> ApplicationResponse:
    job = db.scalar(select(Job).where(Job.id == payload.job_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    applicant = db.scalar(select(User).where(User.id == payload.applicant_user_id))
    if applicant is None:
        raise HTTPException(status_code=404, detail="Applicant user not found.")

    application = Application(
        job_id=payload.job_id,
        applicant_user_id=payload.applicant_user_id,
        cv_file_url=payload.cv_file_url,
        cv_file_hash=payload.cv_file_hash,
        cv_text=payload.cv_text,
    )
    db.add(application)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Application for this job/user already exists.") from exc
    db.refresh(application)

    write_audit_log(
        db,
        actor_user_id=payload.applicant_user_id,
        entity_type="application",
        entity_id=application.id,
        action="created",
        details={"job_id": application.job_id},
    )
    db.commit()

    return ApplicationResponse(
        id=application.id,
        job_id=application.job_id,
        applicant_user_id=application.applicant_user_id,
        cv_file_url=application.cv_file_url,
        cv_file_hash=application.cv_file_hash,
        cv_text=application.cv_text,
        created_at=application.created_at,
    )


@router.post("/payments/confirm", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def confirm_payment(payload: PaymentConfirmRequest, db: Session = Depends(get_db)) -> PaymentResponse:
    payer = db.scalar(select(User).where(User.id == payload.payer_user_id))
    if payer is None:
        raise HTTPException(status_code=404, detail="Payer user not found.")

    payment = db.scalar(select(Payment).where(Payment.eval_id == payload.eval_id))
    if payment is None:
        payment = Payment(
            eval_id=payload.eval_id,
            payer_user_id=payload.payer_user_id,
            amount_wei=payload.amount_wei,
            tx_hash=payload.tx_hash,
            chain_id=payload.chain_id,
            status=PaymentStatus.confirmed,
            payment_metadata=payload.metadata,
            confirmed_at=datetime.now(tz=timezone.utc),
        )
        db.add(payment)
    else:
        payment.payer_user_id = payload.payer_user_id
        payment.amount_wei = payload.amount_wei
        payment.tx_hash = payload.tx_hash
        payment.chain_id = payload.chain_id
        payment.status = PaymentStatus.confirmed
        payment.payment_metadata = payload.metadata
        payment.confirmed_at = datetime.now(tz=timezone.utc)

    db.commit()
    db.refresh(payment)

    write_audit_log(
        db,
        actor_user_id=payload.payer_user_id,
        entity_type="payment",
        entity_id=payment.id,
        action="confirmed",
        details={"eval_id": payment.eval_id, "tx_hash": payment.tx_hash},
    )
    db.commit()

    return PaymentResponse(
        id=payment.id,
        eval_id=payment.eval_id,
        payer_user_id=payment.payer_user_id,
        amount_wei=payment.amount_wei,
        tx_hash=payment.tx_hash,
        status=payment.status,
        chain_id=payment.chain_id,
        metadata=payment.payment_metadata,
        created_at=payment.created_at,
        confirmed_at=payment.confirmed_at,
    )


@router.post("/payments/verify-onchain", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def verify_payment_onchain(payload: PaymentVerifyOnchainRequest, db: Session = Depends(get_db)) -> PaymentResponse:
    if not monad_client.enabled:
        raise HTTPException(status_code=500, detail="Monad client is not configured.")

    payer = db.scalar(select(User).where(User.id == payload.payer_user_id))
    if payer is None:
        raise HTTPException(status_code=404, detail="Payer user not found.")

    try:
        is_paid = monad_client.is_paid(payload.eval_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to verify payment on Monad: {exc}") from exc

    if not is_paid:
        raise HTTPException(status_code=402, detail="Payment is not confirmed on-chain for provided eval_id.")

    payment = db.scalar(select(Payment).where(Payment.eval_id == payload.eval_id))
    metadata = {
        **payload.metadata,
        "source": "onchain_isPaid",
        "eval_id_bytes32": to_bytes32_hex(payload.eval_id),
    }
    if payment is None:
        payment = Payment(
            eval_id=payload.eval_id,
            payer_user_id=payload.payer_user_id,
            amount_wei=payload.amount_wei,
            tx_hash=payload.tx_hash,
            chain_id=payload.chain_id or settings.monad_chain_id,
            status=PaymentStatus.confirmed,
            payment_metadata=metadata,
            confirmed_at=datetime.now(tz=timezone.utc),
        )
        db.add(payment)
    else:
        payment.payer_user_id = payload.payer_user_id
        payment.amount_wei = payload.amount_wei
        payment.tx_hash = payload.tx_hash
        payment.chain_id = payload.chain_id or payment.chain_id or settings.monad_chain_id
        payment.status = PaymentStatus.confirmed
        payment.payment_metadata = metadata
        payment.confirmed_at = datetime.now(tz=timezone.utc)

    db.commit()
    db.refresh(payment)

    write_audit_log(
        db,
        actor_user_id=payload.payer_user_id,
        entity_type="payment",
        entity_id=payment.id,
        action="verified_onchain",
        details={"eval_id": payload.eval_id, "tx_hash": payload.tx_hash},
    )
    db.commit()

    return PaymentResponse(
        id=payment.id,
        eval_id=payment.eval_id,
        payer_user_id=payment.payer_user_id,
        amount_wei=payment.amount_wei,
        tx_hash=payment.tx_hash,
        status=payment.status,
        chain_id=payment.chain_id,
        metadata=payment.payment_metadata,
        created_at=payment.created_at,
        confirmed_at=payment.confirmed_at,
    )


@router.post("/evaluations/jobs", response_model=EvaluationResponse, status_code=status.HTTP_201_CREATED)
def create_evaluation_job(payload: EvaluationJobCreateRequest, db: Session = Depends(get_db)) -> EvaluationResponse:
    application = db.scalar(select(Application).where(Application.id == payload.application_id))
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found.")

    payment = db.scalar(select(Payment).where(Payment.eval_id == payload.eval_id))
    if payment is None or payment.status != PaymentStatus.confirmed:
        raise HTTPException(
            status_code=402,
            detail="Evaluation payment not confirmed. Evaluation cannot start without payment.",
        )
    enforce_onchain_payment_if_enabled(
        db,
        eval_id=payload.eval_id,
        payer_user_id=application.applicant_user_id,
    )

    existing = db.scalar(select(Evaluation).where(Evaluation.id == payload.eval_id))
    if existing is not None:
        raise HTTPException(status_code=409, detail="Evaluation already exists for provided eval_id.")

    evaluation = Evaluation(
        id=payload.eval_id,
        application_id=application.id,
        job_id=application.job_id,
        applicant_user_id=application.applicant_user_id,
        status=EvaluationStatus.queued,
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)

    write_audit_log(
        db,
        actor_user_id=payload.requested_by_user_id,
        entity_type="evaluation",
        entity_id=evaluation.id,
        action="queued",
        details={"application_id": application.id},
    )
    db.commit()

    return EvaluationResponse(
        id=evaluation.id,
        application_id=evaluation.application_id,
        job_id=evaluation.job_id,
        applicant_user_id=evaluation.applicant_user_id,
        status=evaluation.status,
        overall_score=evaluation.overall_score,
        summary_hash=evaluation.summary_hash,
        onchain_commit_tx_hash=evaluation.onchain_commit_tx_hash,
        report_storage_url=evaluation.report_storage_url,
        report_payload=evaluation.report_payload,
        created_at=evaluation.created_at,
        updated_at=evaluation.updated_at,
    )


@router.get("/evaluations/{evaluation_id}", response_model=EvaluationResponse)
def get_evaluation(evaluation_id: str, db: Session = Depends(get_db)) -> EvaluationResponse:
    evaluation = db.scalar(select(Evaluation).where(Evaluation.id == evaluation_id))
    if evaluation is None:
        raise HTTPException(status_code=404, detail="Evaluation not found.")

    return EvaluationResponse(
        id=evaluation.id,
        application_id=evaluation.application_id,
        job_id=evaluation.job_id,
        applicant_user_id=evaluation.applicant_user_id,
        status=evaluation.status,
        overall_score=evaluation.overall_score,
        summary_hash=evaluation.summary_hash,
        onchain_commit_tx_hash=evaluation.onchain_commit_tx_hash,
        report_storage_url=evaluation.report_storage_url,
        report_payload=evaluation.report_payload,
        created_at=evaluation.created_at,
        updated_at=evaluation.updated_at,
    )


@router.post("/evaluations/{evaluation_id}/run", response_model=EvaluationResponse)
def run_evaluation(
    evaluation_id: str,
    payload: EvaluationRunRequest,
    db: Session = Depends(get_db),
) -> EvaluationResponse:
    evaluation = db.scalar(select(Evaluation).where(Evaluation.id == evaluation_id))
    if evaluation is None:
        raise HTTPException(status_code=404, detail="Evaluation not found.")
    if evaluation.status not in {EvaluationStatus.queued, EvaluationStatus.processing}:
        raise HTTPException(status_code=409, detail="Evaluation is not in runnable state.")

    payment = db.scalar(select(Payment).where(Payment.eval_id == evaluation_id))
    if payment is None or payment.status != PaymentStatus.confirmed:
        raise HTTPException(
            status_code=402,
            detail="Evaluation payment not confirmed. Evaluation cannot run.",
        )
    enforce_onchain_payment_if_enabled(
        db,
        eval_id=evaluation_id,
        payer_user_id=evaluation.applicant_user_id,
    )

    application = db.scalar(select(Application).where(Application.id == evaluation.application_id))
    job = db.scalar(select(Job).where(Job.id == evaluation.job_id))
    if application is None or job is None:
        raise HTTPException(status_code=500, detail="Evaluation references missing application or job.")

    cv_text = payload.cv_text or application.cv_text
    if not cv_text:
        raise HTTPException(status_code=422, detail="No CV text available. Provide cv_text in request.")

    evaluation.status = EvaluationStatus.processing
    db.commit()

    report = compute_deterministic_report(
        evaluation_id=evaluation.id,
        job_id=evaluation.job_id,
        cv_text=cv_text,
        jd_text=job.description,
        model_name=payload.model_name,
        model_version=payload.model_version,
        prompt_version=payload.prompt_version,
    )
    summary_hash = hash_report(report)
    report_payload = report.model_dump(mode="json")

    application.cv_text = cv_text
    evaluation.overall_score = report.overallScore
    evaluation.summary_hash = summary_hash
    evaluation.report_payload = report_payload
    evaluation.report_storage_url = f"db://evaluations/{evaluation.id}"
    evaluation.status = EvaluationStatus.completed

    if settings.monad_commit_enabled:
        if not monad_client.can_commit:
            raise HTTPException(status_code=500, detail="Monad commit is enabled but backend signer is not configured.")
        model_material = (
            f"{report.modelMetadata.model_name}:{report.modelMetadata.model_version}:{report.modelMetadata.prompt_version}"
        )
        try:
            tx_hash = monad_client.commit_evaluation(
                eval_id=evaluation.id,
                applicant_commitment=f"{evaluation.applicant_user_id}:{evaluation.job_id}",
                score_bucket=clamp_score_bucket(report.overallScore),
                summary_hash=summary_hash,
                model_version_hash=to_bytes32_hex(model_material),
            )
            evaluation.onchain_commit_tx_hash = tx_hash
        except Exception as exc:
            evaluation.status = EvaluationStatus.failed
            db.commit()
            raise HTTPException(status_code=502, detail=f"Failed to commit evaluation proof on Monad: {exc}") from exc

    db.commit()
    db.refresh(evaluation)

    write_audit_log(
        db,
        actor_user_id=evaluation.applicant_user_id,
        entity_type="evaluation",
        entity_id=evaluation.id,
        action="completed",
        details={"summary_hash": summary_hash},
    )
    db.commit()

    return EvaluationResponse(
        id=evaluation.id,
        application_id=evaluation.application_id,
        job_id=evaluation.job_id,
        applicant_user_id=evaluation.applicant_user_id,
        status=evaluation.status,
        overall_score=evaluation.overall_score,
        summary_hash=evaluation.summary_hash,
        onchain_commit_tx_hash=evaluation.onchain_commit_tx_hash,
        report_storage_url=evaluation.report_storage_url,
        report_payload=evaluation.report_payload,
        created_at=evaluation.created_at,
        updated_at=evaluation.updated_at,
    )
