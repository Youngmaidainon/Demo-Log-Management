"""
Demo Log Management System — FastAPI Backend Application

SIEM-lite platform: multi-source log ingestion, normalization,
search, dashboard, alerting, and multi-tenant RBAC.
"""

import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.database import get_pool, close_pool
from app.routers import auth, ingest, logs, stats, alerts, vector_ingest, admin
from app.services.alert_engine import evaluate_alert_rules
from app.services.retention import run_retention
from app.services.threat_intel import update_threat_intel

# ── Logging ────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("log_management")

# ── Background Scheduler ──────────────────────────────────
scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    # ── Startup ──
    logger.info("🚀 Starting Demo Log Management Backend")

    # Initialize database pool
    await get_pool()
    logger.info("✅ Database pool initialized")

    # Initial Threat Intel fetch
    await update_threat_intel()

    # Start background jobs
    scheduler.add_job(
        evaluate_alert_rules,
        "interval",
        seconds=60,
        id="alert_engine",
        name="Alert Engine",
        replace_existing=True,
    )
    scheduler.add_job(
        run_retention,
        "interval",
        hours=1,
        id="retention",
        name="Retention Manager",
        replace_existing=True,
    )
    scheduler.add_job(
        update_threat_intel,
        "interval",
        hours=1,
        id="threat_intel",
        name="Threat Intel Updater",
        replace_existing=True,
    )
    
    from app.services.metrics import metrics_manager
    scheduler.add_job(
        metrics_manager.flush_to_db,
        "interval",
        seconds=60,
        id="metrics_flush",
        name="Metrics Flusher",
        replace_existing=True,
    )
    
    scheduler.start()
    logger.info("✅ Background scheduler started (alert engine: 60s, retention: 1h, metrics: 60s)")

    yield

    # ── Shutdown ──
    logger.info("Shutting down...")
    scheduler.shutdown(wait=False)
    await close_pool()
    logger.info("👋 Backend stopped")


# ── FastAPI Application ───────────────────────────────────
app = FastAPI(
    title="Demo Log Management API",
    description="SIEM-lite platform — log ingestion, search, dashboard & alerting",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    swagger_ui_oauth2_redirect_url="/api/docs/oauth2-redirect",
)

# ── CORS Middleware ────────────────────────────────────────
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,  # Explicit origins required when credentials are true
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register Routers ──────────────────────────────────────
app.include_router(auth.router, prefix="/api")
app.include_router(ingest.router, prefix="/api")
app.include_router(vector_ingest.router, prefix="/api")
app.include_router(logs.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
app.include_router(alerts.router, prefix="/api")
app.include_router(admin.router, prefix="/api")


# ── Health Check ──────────────────────────────────────────
@app.get("/api/health", tags=["System"])
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "log_management-backend"}

# ── API Root ──────────────────────────────────────────────
@app.get("/api", tags=["System"])
@app.get("/api/", tags=["System"])
async def api_root():
    """API Root endpoint."""
    return {
        "name": "Demo Log Management API",
        "version": "1.0.0",
        "docs_url": "/api/docs",
        "redoc_url": "/api/redoc"
    }
