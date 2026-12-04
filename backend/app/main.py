from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging, logger


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Configure logging and reserve startup/shutdown hooks.

    External service connections (PostgreSQL, Qdrant, Redis) are not
    opened here until the relevant features are implemented.
    """
    configure_logging()
    logger.info(
        "InsightEngine backend starting — env=%s cors_origins=%s",
        settings.app_env,
        list(settings.cors_origins),
    )
    yield
    logger.info("InsightEngine backend shutting down.")


app = FastAPI(
    title="InsightEngine API",
    version="0.1.0",
    description="Enterprise Decision Intelligence Platform — backend API.",
    lifespan=lifespan,
)

# CORS: allow only the configured origins.
# allow_credentials=True enables secure cookie transmission between frontend and backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "Accept"],
    max_age=600,
)


from fastapi.encoders import jsonable_encoder


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"detail": "Request validation failed", "errors": jsonable_encoder(exc.errors())},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    """Avoid exposing internal exception details to API consumers."""
    logger.exception("Unhandled exception in request handler: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred."},
    )


app.include_router(api_router, prefix="/api")
