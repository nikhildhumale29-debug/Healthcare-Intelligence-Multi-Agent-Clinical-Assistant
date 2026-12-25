"""FastAPI application.

For local development: run it only on 127.0.0.1 with synthetic data.
"""

import logging

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy.exc import SQLAlchemyError

from src.api.account import router as account_router
from src.api.admin import router as admin_router
from src.api.admin_patients import router as admin_patients_router
from src.api.admin_tools import router as admin_tools_router
from src.api.appointments import router as appointments_router
from src.api.ask import router as ask_router
from src.api.availability import router as availability_router
from src.api.auth import router as auth_router
from src.api.consent import router as consent_router
from src.api.lab import router as lab_router
from src.api.my_calendar import router as my_calendar_router
from src.api.password import router as password_router
from src.api.patients import router as patients_router
from src.api.sms import router as sms_router
from src.database.health_check import check_database_connection

LOGGER = logging.getLogger("api")

app = FastAPI(title="Healthcare AI Assistant API", version="0.1.0")
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost", "testserver"],
)


@app.exception_handler(SQLAlchemyError)
def database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    # Log the error type only, so patient data stays out of logs.
    LOGGER.error("Database error: %s", type(exc).__name__)
    return JSONResponse(status_code=503, content={"detail": "Database unavailable"})


@app.exception_handler(RedisError)
def session_store_error(request: Request, exc: RedisError) -> JSONResponse:
    LOGGER.error("Redis error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=503, content={"detail": "Session store unavailable"}
    )


@app.middleware("http")
async def block_cross_site_writes(request: Request, call_next):
    """CSRF protection: a browser's Origin must match this server."""
    origin = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origin:
        if origin.split("://", 1)[-1] != request.headers.get("host"):
            return JSONResponse(status_code=403, content={"detail": "Bad origin"})
    return await call_next(request)


v1 = APIRouter(prefix="/api/v1")


@v1.get("/health", tags=["health"])
def health() -> dict[str, str]:
    try:
        check_database_connection()
    except RuntimeError:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok"}


v1.include_router(auth_router)
v1.include_router(patients_router)
v1.include_router(ask_router)
v1.include_router(consent_router)
v1.include_router(password_router)
v1.include_router(appointments_router)
v1.include_router(admin_router)
v1.include_router(account_router)
v1.include_router(admin_tools_router)
v1.include_router(admin_patients_router)
v1.include_router(availability_router)
v1.include_router(my_calendar_router)
v1.include_router(lab_router)
v1.include_router(sms_router)
app.include_router(v1)
