from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.db import engine

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Foundation API for POSTURE_ANALYSIS. "
        "Scientific calculations and clinical interpretation are not exposed yet."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/", tags=["system"])
def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "message": "Foundation API. No real assessment workflows are enabled.",
    }


@app.get("/api/v1/health/live", tags=["health"])
def liveness():
    return {"status": "ok"}


@app.get("/api/v1/health/ready", tags=["health"])
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable")
