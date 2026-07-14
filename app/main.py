import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.core.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs("./data", exist_ok=True)
    logger.info("Data directory ensured at ./data")
    await init_db()
    logger.info("Database tables initialized")

    if settings.telegram_mode == "webhook":
        from app.channels.telegram import close_bot, setup_webhook

        await setup_webhook()

    yield

    if settings.telegram_mode == "webhook":
        from app.channels.telegram import close_bot

        await close_bot()


app = FastAPI(title="Omni AI Assistant", lifespan=lifespan)

if settings.telegram_mode == "webhook":
    from app.channels.telegram import register_webhook

    register_webhook(app)

from app.channels.instagram import router as instagram_router
from app.channels.whatsapp import router as whatsapp_router

app.include_router(instagram_router)
app.include_router(whatsapp_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
