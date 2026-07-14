import logging
from abc import ABC, abstractmethod

import httpx

from app.config import settings
from app.core.conversation_store import (
    get_history,
    get_or_create_client,
    mark_needs_human,
    save_message,
)
from app.core.database import async_sessionmaker, init_db
from app.core.escalation import ESCALATION_MARKER, notify_manager
from app.core.knowledge_base import build_system_prompt

logger = logging.getLogger(__name__)

FALLBACK_MESSAGE = (
    "Извините, сейчас я испытываю технические трудности, я позвал менеджера для ответа"
)


class LLMProvider(ABC):
    @abstractmethod
    async def complete(self, messages: list[dict]) -> str:
        ...


class GroqProvider(LLMProvider):
    def __init__(self) -> None:
        self._api_key = settings.groq_api_key
        self._model = "llama-3.3-70b-versatile"
        self._url = "https://api.groq.com/openai/v1/chat/completions"

    async def complete(self, messages: list[dict]) -> str:
        if not self._api_key:
            raise ValueError("GROQ_API_KEY is not configured")

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                self._url,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self._model,
                    "messages": messages,
                    "temperature": 0.7,
                },
            )
            response.raise_for_status()
            data = response.json()

        return data["choices"][0]["message"]["content"]


class GeminiProvider(LLMProvider):
    def __init__(self) -> None:
        self._api_key = settings.gemini_api_key
        self._model = "gemini-2.0-flash"
        self._url = (
            "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        )

    async def complete(self, messages: list[dict]) -> str:
        if not self._api_key:
            raise ValueError("GEMINI_API_KEY is not configured")

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                self._url,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self._model,
                    "messages": messages,
                    "temperature": 0.7,
                },
            )
            response.raise_for_status()
            data = response.json()

        return data["choices"][0]["message"]["content"]


async def generate_reply(
    channel: str,
    external_id: str,
    user_message: str,
    user_name: str | None = None,
) -> str:
    await init_db()

    async with async_sessionmaker() as session:
        client = await get_or_create_client(session, channel, external_id, user_name)
        await save_message(session, client.id, "user", user_message)

        history = await get_history(session, client.id, limit=10)
        system_prompt = build_system_prompt()
        messages = [{"role": "system", "content": system_prompt}] + history

        reply: str | None = None

        try:
            reply = await GroqProvider().complete(messages)
        except Exception:
            logger.exception("Groq provider failed, trying Gemini fallback")
            try:
                reply = await GeminiProvider().complete(messages)
            except Exception:
                logger.exception("Gemini provider also failed")
                await mark_needs_human(session, client.id)
                await session.commit()
                return FALLBACK_MESSAGE

        if ESCALATION_MARKER in reply:
            reply = reply.replace(ESCALATION_MARKER, "").strip()
            await mark_needs_human(session, client.id)
            await notify_manager(channel, external_id, user_message)
            logger.info(
                "Escalation triggered for %s/%s — marked needs_human",
                channel,
                external_id,
            )

        await save_message(session, client.id, "assistant", reply)
        await session.commit()
        return reply
