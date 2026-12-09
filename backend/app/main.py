from __future__ import annotations

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.config import settings


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    if settings.enable_cloud_logging:
        try:
            import google.cloud.logging

            client = google.cloud.logging.Client()
            client.setup_logging()
            logging.getLogger("mission_x").info("Google Cloud Logging enabled.")
        except Exception as exc:
            logging.getLogger("mission_x").warning("Could not enable Cloud Logging: %s", exc)


configure_logging()

app = FastAPI(
    title="MISSION X — Autonomous Multi-Agent AI Execution Platform",
    version="0.1.0",
    description="Google ADK & Gemini powered multi-agent orchestration backend.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "service": "mission-x-backend"}

