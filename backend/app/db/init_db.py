from app.db.base import Base
from app.db.models import Application, AuditLog, Evaluation, Job, Payment, User  # noqa: F401
from app.db.session import engine


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
