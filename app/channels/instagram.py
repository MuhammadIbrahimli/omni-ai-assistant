import asyncio
import logging

import httpx
from fastapi import APIRouter, HTTPException, Query, Request, Response

from app.channels.base import ChannelAdapter
from app.config import settings
from app.core.llm import generate_reply

logger = logging.getLogger(__name__)

GRAPH_API_URL = "https://graph.facebook.com/v20.0/me/messages"

router = APIRouter()


class InstagramAdapter(ChannelAdapter):
    async def handle_incoming(self, data: dict) -> None:
        try:
            await self._process_entries(data)
        except Exception:
            logger.exception("Failed to handle incoming Instagram message")

    async def _process_entries(self, data: dict) -> None:
        for entry in data.get("entry", []):
            page_id = entry.get("id")
            for messaging in entry.get("messaging", []):
                message = messaging.get("message")
                if not message:
                    continue

                if message.get("is_echo"):
                    logger.debug("Skipping echo message (is_echo=true)")
                    continue

                sender = messaging.get("sender", {})
                sender_id = sender.get("id")
                if not sender_id:
                    continue

                if page_id and sender_id == page_id:
                    logger.debug("Skipping message from page itself (sender=page)")
                    continue

                message_text = message.get("text")
                if not message_text:
                    continue

                user_name = sender.get("name") or sender.get("username")

                logger.info(
                    "Incoming Instagram message from %s (%s)",
                    user_name or "unknown",
                    sender_id,
                )

                reply = await generate_reply(
                    channel="instagram",
                    external_id=sender_id,
                    user_message=message_text,
                    user_name=user_name,
                )
                await self.send_message(sender_id, reply)

    async def send_message(self, external_id: str, text: str) -> None:
        if not settings.instagram_page_access_token:
            logger.error("INSTAGRAM_PAGE_ACCESS_TOKEN is not configured")
            return

        params = {"access_token": settings.instagram_page_access_token}
        payload = {
            "recipient": {"id": external_id},
            "message": {"text": text},
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    GRAPH_API_URL,
                    params=params,
                    json=payload,
                    timeout=30.0,
                )
                response.raise_for_status()
                logger.info("Instagram message sent to %s", external_id)
        except httpx.HTTPStatusError as exc:
            logger.error(
                "Instagram Graph API error for %s: %s %s",
                external_id,
                exc.response.status_code,
                exc.response.text,
            )
        except httpx.HTTPError as exc:
            logger.error("Failed to send Instagram message to %s: %s", external_id, exc)
        except Exception:
            logger.exception("Unexpected error sending Instagram message to %s", external_id)


instagram_adapter = InstagramAdapter()


@router.get("/webhook/instagram")
async def verify_instagram_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
) -> Response:
    if hub_verify_token != settings.instagram_verify_token:
        raise HTTPException(status_code=403, detail="Verification token mismatch")

    logger.info("Instagram webhook verified (hub.mode=%s)", hub_mode)
    return Response(content=hub_challenge, media_type="text/plain")


@router.post("/webhook/instagram")
async def receive_instagram_webhook(request: Request) -> Response:
    try:
        data = await request.json()
        logger.info(
            "Instagram webhook payload: object=%s, entries=%d",
            data.get("object"),
            len(data.get("entry", [])),
        )
        logger.debug("Instagram webhook full payload: %s", data)

        asyncio.create_task(instagram_adapter.handle_incoming(data))
    except Exception:
        logger.exception("Failed to process Instagram webhook")

    return Response(status_code=200, content='{"status":"ok"}', media_type="application/json")
