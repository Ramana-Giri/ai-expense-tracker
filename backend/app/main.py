from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import ensure_indexes, ping_database
from app.routes.mongo_api import router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail fast at startup if MongoDB cannot be reached. This prevents the UI
    # from appearing healthy while requests are guaranteed to fail.
    ping_database()
    ensure_indexes()
    yield


app = FastAPI(
    title="AI Expense Tracker",
    description="MongoDB-backed expense tracker with statement ingestion and Copilot MCP tools.",
    version="3.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list({
        settings.frontend_url,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    }),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router, prefix="/api")


@app.get("/api/health")
def health():
    try:
        ping_database()
        return {
            "status": "ok",
            "database": "connected",
            "database_name": settings.mongodb_database,
            "agent": "copilot_mcp_ready",
        }
    except Exception as exc:
        return {
            "status": "degraded",
            "database": "disconnected",
            "error": str(exc)[:300],
        }


@app.get("/")
def root():
    return {"message": "AI Expense Tracker API", "docs": "/docs", "health": "/api/health"}
