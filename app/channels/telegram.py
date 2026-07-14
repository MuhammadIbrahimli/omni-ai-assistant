import asyncio
import logging
import secrets

from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message
from fastapi import FastAPI, Request, Response

from app.channels.base import ChannelAdapter
from app.config import settings
from app.core.llm import generate_reply

logger = logging.getLogger(__name__)

router = Router()
dp = Dispatcher()
dp.include_router(router)

bot: Bot | None = None
if settings.telegram_bot_token:
    bot = Bot(token=settings.telegram_bot_token)


class TelegramAdapter(ChannelAdapter):
    async def handle_incoming(self, message: Message, **kwargs) -> None:
        if not message.from_user or not message.text:
            return

        external_id = str(message.from_user.id)
        user_name = message.from_user.first_name

        logger.info(
            "Incoming Telegram message from %s (%s)",
            user_name,
            external_id,
        )

        reply = await generate_reply(
            channel="telegram",
            external_id=external_id,
            user_message=message.text,
            user_name=user_name,
        )
        await self.send_message(external_id, reply)

    async def send_message(self, external_id: str, text: str) -> None:
        if bot is None:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
        await bot.send_message(chat_id=int(external_id), text=text)


telegram_adapter = TelegramAdapter()


@router.message(F.text)
async def on_text_message(message: Message) -> None:
    await telegram_adapter.handle_incoming(message)


async def _process_update(update_data: dict) -> None:
    if bot is None:
        return
    try:
        await dp.feed_raw_update(bot=bot, update=update_data)
    except Exception:
        logger.exception("Failed to process Telegram update")


async def _handle_webhook_request(request: Request) -> Response:
    if bot is None:
        return Response(status_code=503, content="Bot not configured")

    secret = settings.telegram_webhook_secret
    if secret:
        header = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not secrets.compare_digest(header, secret):
            return Response(status_code=401, content="Unauthorized")

    try:
        update_data = await request.json()
        asyncio.create_task(_process_update(update_data))
    except Exception:
        logger.exception("Failed to process Telegram webhook")

    return Response(status_code=200, content="{}")


def register_webhook(app: FastAPI, path: str = "/webhook/telegram") -> None:
    """Регистрация webhook-роута FastAPI (аналог SimpleRequestHandler для aiohttp)."""

    if bot is None:
        logger.warning("TELEGRAM_BOT_TOKEN not set — webhook route skipped")
        return

    @app.post(path)
    async def telegram_webhook(request: Request) -> Response:
        return await _handle_webhook_request(request)

    logger.info("Telegram webhook registered at %s", path)


async def setup_webhook() -> None:
    if bot is None:
        return
    if not settings.telegram_webhook_url:
        logger.warning("TELEGRAM_WEBHOOK_URL not set — skipping set_webhook")
        return

    await bot.set_webhook(
        url=settings.telegram_webhook_url,
        allowed_updates=dp.resolve_used_update_types(),
        secret_token=settings.telegram_webhook_secret or None,
    )
    logger.info("Telegram webhook set to %s", settings.telegram_webhook_url)


async def close_bot() -> None:
    if bot is not None:
        await bot.session.close()
