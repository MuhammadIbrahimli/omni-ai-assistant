import logging
from urllib.parse import quote

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

ESCALATION_MARKER = "[NEEDS_HUMAN]"


async def notify_manager(channel: str, external_id: str, user_message: str) -> None:
    if not settings.telegram_bot_token:
        logger.warning("Manager notification skipped: TELEGRAM_BOT_TOKEN is not configured")
        return
    if not settings.manager_telegram_chat_id:
        logger.warning(
            "Manager notification skipped: MANAGER_TELEGRAM_CHAT_ID is not configured"
        )
        return

    text = (
        f"⚠️ Внимание! Клиент в канале {channel} (ID: {external_id}) "
        f"требует внимания менеджера! Последнее сообщение: {user_message}"
    )
    url = (
        f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
        f"?chat_id={settings.manager_telegram_chat_id}&text={quote(text)}"
    )

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            logger.info("Manager escalation notification sent for %s/%s", channel, external_id)
    except httpx.HTTPStatusError as exc:
        logger.error(
            "Telegram API error sending manager notification: %s %s",
            exc.response.status_code,
            exc.response.text,
        )
    except httpx.HTTPError as exc:
        logger.error("Failed to send manager escalation notification: %s", exc)
    except Exception:
        logger.exception("Unexpected error sending manager escalation notification")
