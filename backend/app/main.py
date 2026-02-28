from fastapi import FastAPI

from app.api.persistence_routes import router as persistence_router
from app.api.routes import router
from app.db.init_db import init_db

app = FastAPI(
    title="Blitz Istanbul Backend",
    version="0.1.0",
    description="AI recruitment screening backend foundation",
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


app.include_router(router)
app.include_router(persistence_router)
