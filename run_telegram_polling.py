import asyncio
import logging
import os
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    from app.channels.telegram import bot, dp
    from app.config import settings
    from app.core.database import init_db

    if not settings.telegram_bot_token:
        logger.error("TELEGRAM_BOT_TOKEN is not set in .env")
        sys.exit(1)

    if bot is None:
        logger.error("Telegram bot failed to initialize")
        sys.exit(1)

    os.makedirs("./data", exist_ok=True)
    await init_db()
    logger.info("Starting Telegram bot in polling mode")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
