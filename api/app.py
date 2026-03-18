"""
FastAPI REST API — serves the React UI and exposes all management endpoints.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from api.routes.jobs import router as jobs_router
from api.routes.tickets import router as tickets_router
from api.routes.templates import router as templates_router
from api.routes.rules import router as rules_router
from api.routes.chat import router as chat_router

app = FastAPI(title="DataHarmonizer API", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs_router, prefix="/api")
app.include_router(tickets_router, prefix="/api")
app.include_router(templates_router, prefix="/api")
app.include_router(rules_router, prefix="/api")
app.include_router(chat_router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok"}


# Serve React build in production
ui_build = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ui", "dist")
if os.path.exists(ui_build):
    app.mount("/", StaticFiles(directory=ui_build, html=True), name="ui")
