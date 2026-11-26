from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import ensure_indexes, get_db
from app.routes.mongo_api import router

settings=get_settings()
app=FastAPI(title="AI Expense Tracker — MongoDB + Agent Tools",version="2.0.0")
app.add_middleware(CORSMiddleware,allow_origins=[settings.frontend_url,"http://localhost:5173","http://127.0.0.1:5173","http://localhost:3000"],allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
app.include_router(router,prefix="/api")
@app.on_event("startup")
def startup():
    ensure_indexes()
@app.get("/api/health")
def health():
    try:get_db().command("ping"); return {"status":"ok","database":"connected","database_name":settings.mongodb_database}
    except Exception as exc:return {"status":"degraded","database":"disconnected","error":str(exc)}
@app.get("/")
def root():return {"message":"AI Expense Tracker API","docs":"/docs"}
