"""
PLANTMIND backend -- FastAPI application entrypoint.
"""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import init_db
from app.api import documents, chat, maintenance, compliance, dashboard

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("plantmind")

app = FastAPI(
    title="PLANTMIND API",
    description="Unified Asset & Operations Brain -- Industrial Knowledge Intelligence backend.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()
    logger.info("Database initialized at %s", settings.database_path)
    if not settings.GEMINI_API_KEY:
        logger.warning(
            "GEMINI_API_KEY is not set -- AI features will run in rule-based fallback mode. "
            "Add a key to backend/.env to enable full Gemini reasoning."
        )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url)
    return JSONResponse(status_code=500, content={"detail": f"Internal server error: {exc}"})


app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(maintenance.router)
app.include_router(compliance.router)
app.include_router(dashboard.router)


@app.get("/")
def root():
    return {
        "name": "PLANTMIND API",
        "status": "running",
        "docs": "/docs",
        "gemini_configured": bool(settings.GEMINI_API_KEY),
    }


@app.get("/health")
def health():
    return {"status": "ok"}
