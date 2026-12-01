from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.api.routes.ingestion import router as ingestion_router
from backend.app.api.routes.chat import router as chat_router
from backend.app.api.routes.datasets import router as datasets_router
from backend.app.db.session import engine


app = FastAPI(
    title="ReviewOps AI",
    description="API for intelligent customer review analysis",
    version="0.1.0",
)

app.include_router(ingestion_router)
app.include_router(datasets_router)
app.include_router(chat_router)

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "application": "ReviewOps AI",
        "version": "0.1.0",
    }


@app.get("/health/db")
def database_health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "ok",
            "database": "connected",
        }

    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Database health check failed.",
        ) from exc