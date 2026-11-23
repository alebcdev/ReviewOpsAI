
from fastapi import FastAPI

app = FastAPI(
    title="ReviewOps AI",
    description="API for intelligent customer review analysis",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "application": "ReviewOps AI",
        "version": "0.1.0",
    }
