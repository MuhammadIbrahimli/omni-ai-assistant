import asyncio
import logging

import httpx
from fastapi import APIRouter, HTTPException, Query, Request, Response

from app.channels.base import ChannelAdapter
from app.config import settings
from app.core.llm import generate_reply

logger = logging.getLogger(__name__)

router = APIRouter()


class WhatsAppAdapter(ChannelAdapter):
    async def handle_incoming(self, data: dict) -> None:
        try:
            for entry in data.get("entry", []):
                for change in entry.get("changes", []):
                    value = change.get("value", {})

                    if "statuses" in value:
                        logger.debug("Skipping WhatsApp status notification")
                        continue

                    messages = value.get("messages")
                    if not messages:
                        continue

                    message = messages[0]
                    external_id = message.get("from")
                    if not external_id:
                        continue

                    text_obj = message.get("text")
                    if not text_obj:
                        continue

                    user_message = text_obj.get("body")
                    if not user_message:
                        continue

                    profile = message.get("profile", {})
                    user_name = profile.get("name")
                    if not user_name:
                        contacts = value.get("contacts", [])
                        if contacts:
                            user_name = contacts[0].get("profile", {}).get("name")

                    logger.info(
                        "Incoming WhatsApp message from %s (%s)",
                        user_name or "unknown",
                        external_id,
                    )

                    reply = await generate_reply(
                        channel="whatsapp",
                        external_id=external_id,
                        user_message=user_message,
                        user_name=user_name,
                    )
                    await self.send_message(external_id, reply)
        except Exception:
            logger.exception("Failed to handle incoming WhatsApp message")

    async def send_message(self, external_id: str, text: str) -> None:
        if not settings.whatsapp_access_token:
            logger.error("WHATSAPP_ACCESS_TOKEN is not configured")
            return
        if not settings.whatsapp_phone_number_id:
            logger.error("WHATSAPP_PHONE_NUMBER_ID is not configured")
            return

        url = (
            f"https://graph.facebook.com/v20.0/"
            f"{settings.whatsapp_phone_number_id}/messages"
        )
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": external_id,
            "type": "text",
            "text": {"preview_url": False, "body": text},
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {settings.whatsapp_access_token}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=30.0,
                )
                response.raise_for_status()
                logger.info("WhatsApp message sent to %s", external_id)
        except httpx.HTTPStatusError as exc:
            logger.error(
                "WhatsApp Cloud API error for %s: %s %s",
                external_id,
                exc.response.status_code,
                exc.response.text,
            )
        except httpx.HTTPError as exc:
            logger.error("Failed to send WhatsApp message to %s: %s", external_id, exc)
        except Exception:
            logger.exception("Unexpected error sending WhatsApp message to %s", external_id)


whatsapp_adapter = WhatsAppAdapter()


@router.get("/webhook/whatsapp")
async def verify_whatsapp_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
) -> Response:
    if hub_verify_token != settings.whatsapp_verify_token:
        raise HTTPException(status_code=403, detail="Verification token mismatch")

    logger.info("WhatsApp webhook verified (hub.mode=%s)", hub_mode)
    return Response(content=hub_challenge, media_type="text/plain")


@router.post("/webhook/whatsapp")
async def receive_whatsapp_webhook(request: Request) -> Response:
    try:
        data = await request.json()
        logger.info(
            "WhatsApp webhook payload: object=%s, entries=%d",
            data.get("object"),
            len(data.get("entry", [])),
        )
        logger.debug("WhatsApp webhook full payload: %s", data)

        asyncio.create_task(whatsapp_adapter.handle_incoming(data))
    except Exception:
        logger.exception("Failed to process WhatsApp webhook")

    return Response(status_code=200, content='{"status":"ok"}', media_type="application/json")
