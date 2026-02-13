from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from app.routers import config_generator
from app.ticket_store import init_ticket_db

app = FastAPI(title="数通承载网路由器脚本自动生成工具", version="1.0.0")

raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
allow_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(config_generator.router, prefix="/api")
init_ticket_db()


@app.get("/api/health")
def health():
    return {"status": "ok"}
