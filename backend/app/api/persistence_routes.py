from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Application, AuditLog, Evaluation, EvaluationStatus, Job, Payment, PaymentStatus, User
from app.db.session import get_db
from app.models.api import (
    ApplicationCreateRequest,
    ApplicationResponse,
    EvaluationJobCreateRequest,
    EvaluationResponse,
    JobCreateRequest,
    JobResponse,
    PaymentConfirmRequest,
    PaymentResponse,
    UserCreateRequest,
    UserResponse,
)

router = APIRouter(prefix="/v1", tags=["persistence"])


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
        report_storage_url=evaluation.report_storage_url,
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
        report_storage_url=evaluation.report_storage_url,
        created_at=evaluation.created_at,
        updated_at=evaluation.updated_at,
    )
